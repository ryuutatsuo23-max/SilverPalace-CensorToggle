"""Independent checks after reopening the exact UTOC and UCAS from each ZIP."""
import struct
from collections import Counter
from camera_presets import (FOOT, HORSE, STEM, YAW, Asset, check, chunks, published, unpack, variant)


def verify(files):
    original = published()
    old_index, old = (original[STEM+ext] for ext in ('.utoc', '.ucas'))
    index, data = (files[STEM+ext] for ext in ('.utoc', '.ucas'))
    check(len(old) == len(data) and len(old_index) == len(index), 'Container resized')
    check(index[:4396] == old_index[:4396], 'Directory or offsets changed')
    check(list(chunks(index, data)) == list(chunks(old_index, old)), 'Invalid index')
    allowed = bytearray(old)
    counts, packages = Counter(), 0
    for i, pos, size in chunks(index, data):
        trailer = 4396+i*33+20
        check(index[trailer:trailer+13] == old_index[trailer:trailer+13], 'Chunk flags changed')
        if old[pos:pos+size] == data[pos:pos+size]:
            continue
        packages += 1
        src, dst = Asset(old, pos, size), Asset(data, pos, size)
        states = dst.states()
        check(src.label == dst.label and src.states() == states, 'Schema moved')
        for name, state in states.items():
            counts[name] += 1
            zoom_cfg = dst.fields(state['ZoomCfg'])
            side = dst.fields(state['SocketYCollisionOffsetCfg'])['bEnableSocketYOffset']
            check(data[side.start-1] == 0, 'Side remapping enabled')
            allowed[side.start-1] = 0
            frames = (zoom_cfg['CloseCamera'], zoom_cfg['MidCamera'], state['DefaultCamera'])
            for tag in frames:
                shot = dst.fields(tag)
                check(unpack(data, shot['SocketOffset'], 'ddd')[1] == 0
                      and dst.name(shot['SocketControlMode'].start) == YAW
                      and data[shot['bEnableHorizontalLag'].start-1] == 0, 'Lateral drift')
                check(unpack(data, shot['SocketOffsetModifyCurve'], 'i') == (0,), 'Curve override')
                keys = ['SocketOffsetModifyCurves']
                for key in keys:
                    payload = data[shot[key].span()]
                    check(payload in (bytes(8), struct.pack('<IffI', 2, 0, 1, 0)), 'Live curve')
                # Only the centering fields may differ, including on the horse.
                a = shot['SocketOffset'].start+8
                allowed[a:a+8] = bytes(8)
                allowed[shot['bEnableHorizontalLag'].start-1] = 0
                for key in (*keys, 'SocketControlMode', 'SocketOffsetModifyCurve'):
                    allowed[shot[key].span()] = data[shot[key].span()]
    check(allowed == data, 'Unrelated camera fields changed')
    check(packages == 25 and counts == {**dict.fromkeys(FOOT, 23), **dict.fromkeys(HORSE, 2)},
          'Missing character or mount coverage')
    print(f'{packages} packages, {sum(counts.values())} states, 168 shots checked')


def reject_bad_sources():
    source = published()
    for ext in ('.utoc', '.ucas'):
        name = STEM+ext
        try:
            variant({**source, name: source[name][:-1]})
        except ValueError:
            continue
        raise AssertionError('Accepted unknown camera input')


if __name__ == '__main__':
    source = published()
    verify(variant(source))
    reject_bad_sources()
