"""Read-only checks over four bounded QEMU installation observations. No VM launch."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def inspect(root):
    result = {}
    seen = {}
    for name in ('usblive01', 'usbowner01', 'usblive03', 'full03'):
        folder = root / name
        info = folder / 'report.json'
        if not info.is_file():
            output = result[name] = {'state': 'no completed report'}
            data = (folder / 'owner.serial').read_bytes()
            output['usb_announced'] = b'usb: QEMU USB HARDDRIVE' in data
            output['registered'] = bool(re.search(rb'(?m)^disk [0-9]+: .*USB.*MiB', data))
            continue
        report = json.loads(info.read_bytes())
        src = root / report['boot_run']
        if src not in seen:
            seen[src] = digest(src/'made.iso')
        expect(seen[src] == report['sha256'], 'source changed')
        build = json.loads((src/'report.json').read_bytes())
        expect(build['input'] == report['input'] and build['success'], 'source and inputs differ')
        output = result[name] = {
            'report_sha256':digest(info),
            'state':'complete' if report['success'] else 'failed',
            'issue':report.get('error','').partition('\n')[0],
            'source_sha256':report['sha256'], 'commit':report['input']['base'],
            'boot_run':report['boot_run'], 'resumed_from':report.get('resumed_from'),
            'writes':report['install']['writes'], 'phases':{}}
        writes = report['install']['writes']
        for step in ('live','settled','opened','review','cancel'):
            if step in writes:
                expect(writes[step]['target'] == 0, 'target wrote before consent')
        expect(writes['installed']['target'] > 0,'no target writes')
        expect(len({writes[x]['source'] for x in ('review','cancel','installed')}) == 1,'USB source changed after review')
        for phase, img in [('install','installed.img'),('owner','enrolled.img'),('reopen',None),('second','neighbors.img')]:
            if phase not in report:
                continue
            fdir = root/report['resumed_from'] if phase == 'install' and report.get('resumed_from') else folder
            proof = report[phase]
            expect(proof['snapshot'] and not proof['network_device'] and proof['base_images_unchanged'], 'backing images or isolation changed')
            expect(proof['source_attached'] == (phase == 'install'), 'unexpected live medium')
            expect(proof['target_bytes']==192*1024*1024,'target size')
            images = {k:digest(fdir/k) for k in proof if k.endswith('.png')}
            for k,h in images.items():
                expect(proof[k]['sha256'] == h,'screenshot changed '+k)
            entry = output['phases'][phase] = {
                'screenshots_checked':len(images),
                'serial_sha256':digest(fdir/(phase+'.serial')),
                'screenshot_sha256':{k:h for k,h in images.items() if k in ('install-done.png','owner-shop.png','reopen-readback.png','reopen-count.png','second-separate.png')},
                'checks':proof['checks']}
            if 'export_sha256' in proof:
                export_path=fdir/img
                if export_path not in seen:
                    seen[export_path] = digest(export_path)
                expect(seen[export_path]==proof['export_sha256'],'target export changed')
                entry['export_sha256']=seen[export_path]
            if 'private_readback' in proof:
                entry['private_readback']=proof['private_readback']
    expect(result['usbowner01']['resumed_from']=='usblive01','wrong setup')
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',type=Path)
    print(json.dumps(inspect(p.parse_args().runs),indent=2))
