"""Independent checks after reopening the exact UTOC and UCAS from each ZIP."""
import struct
from collections import Counter
from camera_presets import (FOOT, HORSE, INDOOR, STEM, YAW, Asset, assets, check, chunks,
                            indoor_variant, published, unpack, variant)


def verify_original(files):
    """Keep the original Free Camera Pitch configuration, including its dynamic offsets."""
    source = published()
    names = (STEM+'.utoc', STEM+'.ucas')
    check(files == {name: source[name] for name in names}, 'Original framing data changed')
    index, data = (files[name] for name in names)
    counts = Counter()
    for asset in assets(index, data):
        mounted = asset.label.endswith(('VehicleHorse', 'VehicleRaceHorse'))
        for name, state in asset.states(HORSE if mounted else (*FOOT, INDOOR)).items():
            zoom = asset.fields(state['ZoomCfg'])
            for frame in (zoom['CloseCamera'], zoom['MidCamera'], state['DefaultCamera']):
                shot = asset.fields(frame)
                low, high = unpack(data, shot['PitchLimit'], 'dd')
                check(abs(low+89.9) < .001 and abs(high-89.9) < .001, 'Unexpected tilt limits')
                if frame == state['DefaultCamera'] and name == FOOT[0]:
                    check(unpack(data, shot['SocketOffset'], 'ddd')[1] != 0, 'Lost shoulder offset')
                counts['mounted' if mounted else 'indoor' if name == INDOOR else 'outdoor'] += 1
    check(counts == {'mounted': 30, 'indoor': 69, 'outdoor': 138}, 'Missing angle presets')
    print('237 shots checked, original Unlocked Angles camera files unchanged')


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


def verify_indoor(centered, files):
    """Reconstruct only the allowed field edits, including the 23 package digests."""
    old_index, old = (centered[STEM+ext] for ext in ('.utoc', '.ucas'))
    index, data = (files[STEM+ext] for ext in ('.utoc', '.ucas'))
    original = list(chunks(old_index, old))
    check(list(chunks(index, data)) == original, 'Indoor layout changed')
    expected, expected_index = bytearray(old), bytearray(old_index)
    labels = set()
    shots = 0
    for i, pos, size in original:
        if old[pos:pos+size] == data[pos:pos+size]:
            continue
        src, dst = Asset(old, pos, size), Asset(data, pos, size)
        check(src.label == dst.label and dst.label not in labels
              and not dst.label.endswith(('VehicleHorse', 'VehicleRaceHorse')), 'Wrong indoor asset')
        labels.add(dst.label)
        states = dst.states((INDOOR, FOOT[0]))
        check(src.states((INDOOR, FOOT[0])) == states, 'Indoor schema moved')
        room = states[INDOOR]
        zoom, obs = (dst.fields(room[name]) for name in ('ZoomCfg', 'ObserveCfg'))
        ground = src.fields(states[FOOT[0]]['ZoomCfg'])
        check(dst.name(zoom['ZoomTag'].start) == 'Interior'
              and all(dst.name(dst.fields(cfg['ZoomTagName'])['ID'].start) == 'Interior'
                      for cfg in (zoom, obs)), 'Indoor zoom group mismatch')
        check(unpack(data, zoom['ZoomStep'], 'f')[0] > 0
              and unpack(data, zoom['ZoomInterpSpeed'], 'f')[0] > 0
              and unpack(data, zoom['ZoomCurve'], 'i')[0] < 0
              and data[obs['bObserveEnabled'].start-1] == 16, 'No indoor zoom or Observe')
        expected[zoom['bZoomEnabled'].start-1] = 16
        expected[zoom['ZoomCurve'].span()] = old[ground['ZoomCurve'].span()]
        expected[zoom['ZoomMidValue'].span()] = struct.pack('<f', 0.5)
        expected[obs['ZoomEnterThreshold'].span()] = struct.pack('<f', 0)
        side = dst.fields(room['SocketYCollisionOffsetCfg'])
        expected[side['bEnableSocketYOffset'].start-1] = 0
        active = src.fields(room['DefaultCamera'])
        height = unpack(old, active['SocketOffset'], 'ddd')[2]
        actor = unpack(old, active['ActorOffset'], 'ddd')
        check(actor[:2] == (0, 0), 'Unexpected indoor pivot')
        for key, length in ((zoom['CloseCamera'], 120), (zoom['MidCamera'], 150),
                            (room['DefaultCamera'], 180)):
            shot = dst.fields(key)
            check(dst.name(shot['SocketControlMode'].start) == YAW
                  and unpack(data, shot['TargetOffset'], 'ddd') == (0, 0, 0)
                  and unpack(data, shot['SocketOffsetModifyCurve'], 'i') == (0,)
                  and data[shot['SocketOffsetModifyCurves'].span()] == bytes(8), 'Side drift')
            check(data[shot['bProbeInstantPushIn'].start-1] == 16
                  and data[shot['bProbeInstantPushOut'].start-1] == 16
                  and unpack(data, shot['CollisionProbeSize'], 'f') == (12,), 'Indoor collision probe')
            low, high = unpack(data, shot['PitchLimit'], 'dd')
            check(low < -89 and high > 89, 'Indoor tilt limited')
            expected[shot['bEnableHorizontalLag'].start-1] = 0
            expected[shot['ActorOffset'].span()] = struct.pack('<ddd', *actor)
            expected[shot['SocketOffset'].span()] = struct.pack('<ddd', 0, 0, height)
            expected[shot['DefaultFOV'].span()] = struct.pack('<f', 80)
            expected[shot['CollisionProbeSize'].span()] = struct.pack('<f', 12)
            expected[shot['SpringLength'].span()] = struct.pack('<f', length)
            curves = shot['ArmLengthModifyCurves'].span()
            if old[curves] != bytes(8):
                check(len(old[curves]) == 16, 'Unknown indoor length binding')
                expected[curves] = struct.pack('<IffI', 2, 0, 1, 0)
            shots += 1
    check(len(labels) == 23 and shots == 69, 'Missing indoor shots')
    check(expected == data, 'Unrelated or missing indoor edits')
    list(chunks(expected_index, expected, refresh=True))
    check(expected_index == index, 'Unrelated indoor index change')
    print('23 indoor presets, 69 shots checked, other data unchanged')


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
    verify_original({STEM+ext: source[STEM+ext] for ext in ('.utoc', '.ucas')})
    reject_bad_sources()
    centered = variant(source)
    verify(centered)
    rooms = indoor_variant(centered)
    verify_indoor(centered, rooms)
    for altered in (centered, rooms):
        try:
            verify_original(altered)
        except ValueError:
            continue
        raise AssertionError('Accepted centering in the original framing edition')
    for bad in (source, rooms):
        try:
            indoor_variant(bad)
        except ValueError:
            continue
        raise AssertionError('Accepted mismatched or already edited indoor base')
