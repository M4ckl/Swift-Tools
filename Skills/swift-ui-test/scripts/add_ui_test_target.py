#!/usr/bin/env python3
"""Adds a UI test target and its own scheme to an Xcode project.

  add_ui_test_target.py Path/App.xcodeproj

Copies the settings of the existing unit test target. Works only for projects whose folders are synchronized
(Xcode 16 or newer). Puts the project file back if Xcode can't read the result.
"""
import json, os, re, shutil, subprocess, sys, uuid


def fail(why):
    sys.exit(why + '\nNothing was changed. Add it in Xcode: File > New > Target > UI Testing Bundle.')


def new_id():
    return uuid.uuid4().hex[:24].upper()


project = os.path.abspath(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
path = os.path.join(project, 'project.pbxproj')
text = original = open(path, encoding='utf-8').read()
data = json.loads(subprocess.run(['plutil', '-convert', 'json', '-o', '-', path], capture_output=True, text=True, check=True).stdout)
objects = data['objects']
root_id = data['rootObject']
root = objects[root_id]
targets = {i: objects[i] for i in root['targets']}
kind = lambda t: t.get('productType', '').split('.')[-1]
if any(kind(t) == 'ui-testing' for t in targets.values()):
    fail('There is already a UI test target.')
apps = [i for i, t in targets.items() if kind(t) == 'application']
units = [i for i, t in targets.items() if kind(t) == 'unit-test' and t.get('fileSystemSynchronizedGroups')]
if len(apps) != 1 or not units:
    fail('This needs exactly one app target, and a unit test target with a synchronized folder.')
app_id, unit = apps[0], targets[units[0]]
app = targets[app_id]['name']
name = app + 'UITests'
folder = os.path.join(os.path.dirname(project), name)
unit_group = objects[unit['fileSystemSynchronizedGroups'][0]]
if os.path.exists(folder) or unit_group.get('sourceTree') != '<group>' or '/' in unit_group.get('path', ''):
    fail(f'The folder {name} already exists, or the project keeps its folders in an unusual place.')

ids = {k: new_id() for k in ('group', 'product', 'target', 'sources', 'frameworks', 'resources', 'proxy', 'dependency', 'list')}


def quote(v):
    return v if re.fullmatch(r'[\w./]+', v) else '"' + v.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def write(v, depth):
    tab = '\t' * depth
    if isinstance(v, dict):
        return '{\n' + ''.join(f'{tab}\t{quote(k)} = {write(x, depth + 1)};\n' for k, x in v.items()) + tab + '}'
    if isinstance(v, list):
        return '(\n' + ''.join(f'{tab}\t{write(x, depth + 1)},\n' for x in v) + tab + ')'
    return quote(str(v))


def add(section, key, value, comment):
    """Adds an object at the end of its section, making the section if it's missing."""
    global text
    item = f'\t\t{key} /* {comment} */ = {write(value, 2)};\n'
    end = f'/* End {section} section */'
    if end in text:
        text = text.replace(end, item + end, 1)
        return
    block = f'/* Begin {section} section */\n{item}{end}\n\n'
    later = [m for m in re.finditer(r'/\* Begin (\w+) section \*/', text) if m[1] > section]
    at = later[0].start() if later else text.index('\t};\n\trootObject')
    text = text[:at] + block + text[at:]


def append(owner, field, key, comment):
    """Adds an item to a list of an existing object."""
    global text
    m = re.search(rf'^\t\t{owner}( /\*.*?\*/)? = \{{.*?^\t\t\}};', text, re.S | re.M)
    body = m and re.sub(rf'(\t{field} = \(.*?)(\n\t*\);)', lambda x: f'{x[1]}\n\t\t\t\t{key} /* {comment} */,{x[2]}', m[0], count=1, flags=re.S)
    if not m or body == m[0]:
        fail('The project file looks different from what this script knows.')
    text = text.replace(m[0], body, 1)


add('PBXFileReference', ids['product'], {'isa': 'PBXFileReference', 'explicitFileType': 'wrapper.cfbundle', 'includeInIndex': '0',
                                         'path': name + '.xctest', 'sourceTree': 'BUILT_PRODUCTS_DIR'}, name + '.xctest')
add('PBXFileSystemSynchronizedRootGroup', ids['group'], {'isa': 'PBXFileSystemSynchronizedRootGroup', 'path': name, 'sourceTree': '<group>'}, name)
for k, isa in (('sources', 'PBXSourcesBuildPhase'), ('frameworks', 'PBXFrameworksBuildPhase'), ('resources', 'PBXResourcesBuildPhase')):
    # Same fields as the unit test target's phase, because they differ between Xcode versions.
    model = next(objects[p] for p in unit['buildPhases'] if objects[p]['isa'] == isa) if any(objects[p]['isa'] == isa for p in unit['buildPhases']) else {'isa': isa}
    add(isa, ids[k], {**model, 'files': []}, isa[3:-10])
add('PBXContainerItemProxy', ids['proxy'], {'isa': 'PBXContainerItemProxy', 'containerPortal': root_id, 'proxyType': '1',
                                            'remoteGlobalIDString': app_id, 'remoteInfo': app}, 'PBXContainerItemProxy')
add('PBXTargetDependency', ids['dependency'], {'isa': 'PBXTargetDependency', 'target': app_id, 'targetProxy': ids['proxy']}, 'PBXTargetDependency')
configurations = []
for old in objects[unit['buildConfigurationList']]['buildConfigurations']:
    config = objects[old]
    settings = {k: v for k, v in config['buildSettings'].items() if k not in ('BUNDLE_LOADER', 'TEST_HOST')}
    settings['TEST_TARGET_NAME'] = app
    bundle = settings.get('PRODUCT_BUNDLE_IDENTIFIER', '')
    settings['PRODUCT_BUNDLE_IDENTIFIER'] = bundle.replace(unit['name'], name) if unit['name'] in bundle else bundle + '.ui'
    configurations.append(new_id())
    add('XCBuildConfiguration', configurations[-1], {**config, 'buildSettings': dict(sorted(settings.items()))}, config['name'])
add('XCConfigurationList', ids['list'], {**objects[unit['buildConfigurationList']], 'buildConfigurations': configurations},
    f'Build configuration list for PBXNativeTarget "{name}"')
add('PBXNativeTarget', ids['target'], {
    'isa': 'PBXNativeTarget', 'buildConfigurationList': ids['list'],
    'buildPhases': [ids['sources'], ids['frameworks'], ids['resources']], 'buildRules': [], 'dependencies': [ids['dependency']],
    'fileSystemSynchronizedGroups': [ids['group']], 'name': name, 'productName': name, 'productReference': ids['product'],
    'productType': 'com.apple.product-type.bundle.ui-testing'}, name)
append(root['mainGroup'], 'children', ids['group'], name)
if root.get('productRefGroup'):
    append(root['productRefGroup'], 'children', ids['product'], name + '.xctest')
append(root_id, 'targets', ids['target'], name)

reference = lambda i, product, blueprint: f'''<BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "{i}"
               BuildableName = "{product}"
               BlueprintName = "{blueprint}"
               ReferencedContainer = "container:{os.path.basename(project)}">
            </BuildableReference>'''
scheme = f'''<?xml version="1.0" encoding="UTF-8"?>
<Scheme
   version = "1.7">
   <BuildAction
      parallelizeBuildables = "YES"
      buildImplicitDependencies = "YES">
      <BuildActionEntries>
         <BuildActionEntry
            buildForTesting = "YES"
            buildForRunning = "YES"
            buildForProfiling = "NO"
            buildForArchiving = "NO"
            buildForAnalyzing = "NO">
            {reference(app_id, app + '.app', app)}
         </BuildActionEntry>
      </BuildActionEntries>
   </BuildAction>
   <TestAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      shouldUseLaunchSchemeArgsEnv = "YES">
      <Testables>
         <TestableReference
            skipped = "NO">
            {reference(ids['target'], name + '.xctest', name)}
         </TestableReference>
      </Testables>
   </TestAction>
</Scheme>
'''
scheme_path = os.path.join(project, 'xcshareddata', 'xcschemes', name + '.xcscheme')
os.makedirs(folder)
os.makedirs(os.path.dirname(scheme_path), exist_ok=True)
open(scheme_path, 'w').write(scheme)
open(path, 'w', encoding='utf-8').write(text)
check = subprocess.run(['xcodebuild', '-list', '-json', '-project', project], capture_output=True, text=True, stdin=subprocess.DEVNULL)
if check.returncode or f'"{name}"' not in check.stdout:
    open(path, 'w', encoding='utf-8').write(original)
    os.remove(scheme_path)
    os.rmdir(folder)
    fail('Xcode could not read the new project file:\n' + check.stderr[-800:])
print(f'Added the target and scheme {name}. Put the tests in {folder}')
