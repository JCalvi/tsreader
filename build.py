"""Build only TsReader and its native prerequisites in a disposable directory."""
import argparse
import pathlib
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent
REV = 'd1f11e283bd918521b1613b3488fe417fa2e5157'
URL = 'https://github.com/MediaPortal/MediaPortal-1.git'
NS = 'http://schemas.microsoft.com/developer/msbuild/2003'
ET.register_namespace('', NS)


def prepare(work):
    subprocess.run(['git', 'clone', '--depth=1', '--filter=blob:none', '--sparse',
                    '--branch', 'Release_1.39.0', URL, work], check=True)
    rev = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=work, text=True).strip()
    if rev != REV:
        raise RuntimeError('Unexpected MediaPortal revision ' + rev)
    subprocess.run(['git', 'sparse-checkout', 'set', *[
        'DirectShowFilters/' + name for name in
        ('baseclasses', 'DvbCoreUtils', 'LiveMedia555', 'shared', 'DVBSubtitle3/Source')
    ]], cwd=work, check=True)
    filters = work / 'DirectShowFilters'
    shutil.copytree(ROOT / 'DirectShowFilters/TsReader', filters / 'TsReader',
                    ignore=shutil.ignore_patterns('bin', 'obj', '*.user'))
    # These projects use the Windows SDK headers. Drop only the legacy DirectX
    # package check in disposable copies. Leave upstream source and projects intact.
    for name in ('DvbCoreUtils', 'LiveMedia555', 'TsReader'):
        path = filters / name / (name + '.vcxproj')
        tree = ET.parse(path)
        root = tree.getroot()
        check = root.find("{*}Target[@Name='EnsureNuGetPackageBuildImports']")
        errors = check.findall('{*}Error')
        if len(errors) != 1 or 'DirectX_9_SDK.10.6.0' not in errors[0].get('Condition', ''):
            raise RuntimeError('Unexpected package check in ' + name)
        root.remove(check)
        tree.write(path, encoding='utf-8', xml_declaration=True)
    return filters


def stamp_version(header, number):
    if not 1 <= number <= 65535:
        raise ValueError("Build number must fit a Windows version component")
    text = header.read_text(encoding='utf-8')
    for old, new in (('#define TSREADER_VERSION 0', f'#define TSREADER_VERSION {number}'),
                     ('"1.40.0.0', f'"1.40.{number}.0')):
        if text.count(old) != 1:
            raise ValueError(f"Unexpected version template in {header}")
        text = text.replace(old, new)
    header.write_text(text, encoding='utf-8')


def build(platform, number=None):
    with tempfile.TemporaryDirectory(prefix='tsreader-') as temp:
        filters = prepare(pathlib.Path(temp) / 'mp')
        if number is not None:
            stamp_version(filters / 'TsReader/source/version.h', number)
        for project in ('baseclasses/BaseClasses', 'TsReader/TsReader'):
            subprocess.run(['msbuild', project + '.vcxproj', '/m:2', '/v:minimal',
                            '/p:Configuration=Release', '/p:Platform=' + platform,
                            '/p:SolutionDir=' + filters.as_posix() + '/'],
                           cwd=filters, check=True)
        dest = ROOT / 'dist' / platform
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(filters / 'TsReader/bin/Release/TsReader.ax', dest / 'TsReader.ax')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=['Win32', 'x64'])
    parser.add_argument('--build-number', type=int, help='Release build number for Windows resources')
    args = parser.parse_args()
    build(args.platform, args.build_number)
