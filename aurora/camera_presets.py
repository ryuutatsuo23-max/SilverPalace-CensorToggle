"""Center only known exploration presets in the published v0.3.0 camera data."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
from blake3 import blake3

RELEASE = HERE.parent / 'dist/SilverPalace-CensorToggle-Unlocked-Angles-Aurora-v0.3.0.zip'
DIGEST = 'edcead66629c3e010c1c38e681203e5246630cf3786fd22f6ccd4d746b8c729e'
STEM = 'pakchunk0-CameraUnlock-WindowsClient_99_P'
FOOT = ('EP_EXPLORE_VELOCITY_STATE', 'EP_EXPLORE_SPEED_MODIFY')
INDOOR = 'EP_EXPLORE_INDOOR'
HORSE = ('EP_VEHICLE_EXPLORE_VELOCITY_STATE', 'EP_VEHICLE_EXPLORE_SPEED_MODIFY_STATE',
         'EP_VEHICLE_FLY_VELOCITY_STATE', 'EP_VEHICLE_EXPLORE_FLY_SPEED_MODIFY_STATE',
         'EP_VEHICLE_EXPLORE_FLY_SPECIAL_MOVEMENT')
SPRINT = ['ECameraSpecialMovementTypes::CSMT_Vehicle_Fly_Sprint' + s for s in ('Start', 'Loop')]
YAW = 'ESocketOffsetControlMode::YawPitch'
MOTION = 'ESocketOffsetControlMode::MovementAndViewRot'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def published():
    check(RELEASE.is_file() and RELEASE.resolve() == RELEASE, 'Unexpected source')
    data = RELEASE.read_bytes()
    check(sha256(data).hexdigest() == DIGEST, 'Unknown Unlocked Angles release')
    with ZipFile(BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def u(data, i, size=4, order='little'):
    return int.from_bytes(data[i:i+size], order)


def chunks(toc, cas, refresh=False):
    # This V7 IoStore has no compression or partitions. The TOC has one
    # 33-byte metadata record per chunk with a 20-byte content digest.
    check(len(toc) == 5419 and len(cas) == 6970151 and toc[16] == 7
          and struct.unpack_from('<6I', toc, 20) == (144, 31, 129, 12, 0, 32)
          and u(toc, 44) == 65536 and u(toc, 80) == 8, 'Unexpected container')
    pos = 0
    for i in range(31):
        entry = 144 + 31*12 + i*10
        start = u(toc, entry, 5, 'big')
        size = u(toc, entry+5, 5, 'big')
        check(start % 65536 == 0 and size > 0, 'Invalid chunk')
        for cursor in range(0, size, 65536):
            block = 144 + 31*22 + (start+cursor)//65536*12
            length = min(65536, size-cursor)
            check(u(toc, block, 5) == pos+cursor and u(toc, block+5, 3) == length
                  and u(toc, block+8, 4) == length, 'Non-contiguous or compressed block')
        at = len(toc) - (31-i)*33
        digest = blake3(cas[pos:pos+size]).digest(20)
        if refresh:
            toc[at:at+20] = digest
        check(toc[at:at+20] == digest, f'Invalid chunk {i}')
        yield i, pos, size
        pos += size
    check(pos == len(cas), 'Unaccounted bytes')


@dataclass(frozen=True)
class Tag:
    name: str
    types: tuple
    start: int
    end: int

    def span(self):
        return slice(self.start, self.end)


class Asset:
    """Parse tagged properties in the known EntryPointConfig data assets."""
    def __init__(self, data, start, size):
        self.data = data
        self.end = start + size
        a = start + 92
        count, total = struct.unpack_from('<II', data, a)
        check(100 < count < 400 and total < size, 'Unexpected names')
        header = a + 16 + 8*count
        lengths = struct.unpack_from(f'>{count}H', data, header)
        check(sum(lengths) == total, 'Name table mismatch')
        self.names = []
        p = header+2*count
        for n in lengths:
            self.names.append(data[p:p+n].decode('ascii'))
            p += n
        self.label = self.names[-2]
        check(self.label.startswith('DA_EntryPointConfig_'), 'Unknown asset')
        self.start = start+u(data, start+4)
        check(p <= self.start < self.end, 'Package header')

    def name(self, at):
        ident = u(self.data, at, 8)
        check(ident < len(self.names), f'Unexpected name at {at}')
        return self.names[ident]

    def tag(self, at):
        name = self.name(at)
        at += 8
        if name == 'None':
            return Tag(name, (), at, at)
        types, todo = [], 1
        while todo:
            check(len(types) < 10, 'Invalid type tree')
            types.append(self.name(at))
            todo += u(self.data, at+8)-1
            at += 12
        size, flags = u(self.data, at), self.data[at+4]
        check(flags in (0, 8, 16) and at+5+size <= self.end, f'Unexpected tag {name}')
        return Tag(name, tuple(types), at+5, at+5+size)

    def fields(self, tag, skip=0):
        at = tag.start+skip
        result = {}
        while at < tag.end:
            item = self.tag(at)
            if item.name == 'None':
                check(item.end == tag.end, 'Unexpected struct tail')
                return result
            check(item.name not in result and item.end <= tag.end, f'Invalid field {item.name}')
            result[item.name] = item
            at = item.end
        raise ValueError(f'Unterminated {tag.name}')

    def states(self, names=None):
        if names is None:
            names = HORSE if self.label.endswith(('VehicleHorse', 'VehicleRaceHorse')) else FOOT
        result = {}
        for state in names:
            needle = struct.pack('<Q', self.names.index(state))
            pos = self.start
            while (at := self.data.find(needle, pos, self.end)) >= 0:
                pos = at+8
                # EPID is an FName in SP_EntryPointID followed immediately
                # by EPConfig_V2. Ignore references to this state elsewhere.
                if at < self.start+74 or u(self.data, at-74, 8) != self.names.index('EPID'):
                    continue
                tag = self.tag(at-74)
                ident = self.fields(tag)['ID']
                config = self.tag(tag.end)
                check(tag.types[:2] == ('StructProperty', 'SP_EntryPointID')
                      and ident.start == at and self.name(at) == state
                      and config.name == 'EPConfig_V2' and config.types[1] == 'InstancedStruct'
                      and u(self.data, config.start+4) == config.end-config.start-8
                      and state not in result, 'Unrecognized camera entry')
                fields = self.fields(config, 8)
                if state == HORSE[-1]:
                    moves = fields['StateConfigMap']
                    check(u(self.data, moves.start) == 4, 'Unexpected movement rows')
                    group = self.tag(moves.start+4)
                    check(group.name == 'TypeGroup' and group.end-group.start == 20
                          and u(self.data, group.start) == 2
                          and [self.name(group.start+n) for n in (4, 12)] == SPRINT, 'Not sprint start/loop')
                    camera = self.tag(group.end)
                    check(camera.name == 'StateConfig' and camera.types[1] == 'SPExploreCameraStateConfig'
                          and camera.end < moves.end, 'Missing sprint camera')
                    fields = self.fields(camera)
                result[state] = fields
        check(tuple(result) == names, f'Incomplete state set in {self.label}')
        return result


def assets(toc, cas):
    # The container header, system, battle templates and generic state
    # tables are left byte-for-byte identical to the angles release.
    for i, start, size in chunks(toc, cas):
        if i not in (2, 5, 6, 14, 19, 27):
            yield Asset(cas, start, size)


def unpack(data, tag, fmt):
    check(tag.end-tag.start == struct.calcsize('<'+fmt), f'Bad size for {tag.name}')
    return struct.unpack_from('<'+fmt, data, tag.start)


def set_value(data, tag, payload):
    check(tag.end-tag.start == len(payload), f'Cannot resize {tag.name}')
    data[tag.span()] = payload


def boolean(data, tag, enabled):
    check(tag.types == ('BoolProperty',) and tag.start == tag.end
          and data[tag.start-1] in (0, 16), f'Invalid boolean {tag.name}')
    data[tag.start-1] = 16 if enabled else 0


def clear_map(data, tag):
    # UE serialized map = removal count, keys, addition count, pairs.
    # Replace a single (0, curve) binding with removals for the normalized
    # endpoints. This leaves an empty map with no null curve and no resizing.
    check(tag.types == ('MapProperty', 'FloatProperty', 'ObjectProperty'), 'Unexpected curve map')
    if data[tag.span()] == bytes(8):
        return
    removed, added, key, curve = unpack(data, tag, 'IIfi')
    check((removed, added, key) == (0, 1, 0) and curve < 0, 'Unknown curve association')
    set_value(data, tag, struct.pack('<IffI', 2, 0, 1, 0))


def center(asset, dest, shot):
    offset = shot['SocketOffset']
    x, y, z = unpack(dest, offset, 'ddd')
    check(x == 0 and abs(y) <= 150 and abs(z) < 100, 'Unknown socket')
    set_value(dest, offset, struct.pack('<ddd', x, 0, z))
    clear_map(dest, shot['SocketOffsetModifyCurves'])
    curve = shot['SocketOffsetModifyCurve']
    check(curve.types == ('ObjectProperty',) and unpack(dest, curve, 'i')[0] <= 0, 'Unknown curve')
    set_value(dest, curve, bytes(4))
    mode = shot['SocketControlMode']
    check(asset.name(mode.start) in (YAW, MOTION), 'Unexpected socket mode')
    set_value(dest, mode, struct.pack('<Q', asset.names.index(YAW)))
    boolean(dest, shot['bEnableHorizontalLag'], False)


def edit_asset(asset, dest):
    original = asset.data
    states = asset.states()
    for name, state in states.items():
        cfg = asset.fields(state['ZoomCfg'])
        far = state['DefaultCamera']
        frames = (cfg['CloseCamera'], cfg['MidCamera'], far)
        if name == HORSE[-1]:
            shot = asset.fields(far)
            check(unpack(original, shot['SpringLength'], 'f') == (330,)
                  and unpack(original, shot['DefaultFOV'], 'f') == (115,)
                  and unpack(original, shot['SocketOffset'], 'ddd') == (0, 120, 20),
                  'Sprint signature changed')
        side = asset.fields(state['SocketYCollisionOffsetCfg'])
        boolean(dest, side['bEnableSocketYOffset'], False)
        for tag in frames:
            check(tag.types[:2] == ('StructProperty', 'CameraBasicConfig'), 'Unknown camera shot')
            center(asset, dest, asset.fields(tag))
    return len(states)


def variant(files):
    toc, cas = files[STEM+'.utoc'], files[STEM+'.ucas']
    check(sha256(toc).hexdigest() == '199e32ce8a1ab8855c50693837825c24ba151fcdcf1722668f5ce4b8d9b952bd'
          and sha256(cas).hexdigest() == '4d18a2c1a29b01fd7a5415fc1cc800a6de8935683c9f3a505d648b4b1a63005c',
          'Unexpected camera mod version')
    index, result = bytearray(toc), bytearray(cas)
    totals = Counter(edit_asset(asset, result) for asset in assets(toc, cas))
    check(totals == {2: 23, 5: 2}, 'Missing camera presets')
    list(chunks(index, result, refresh=True))
    return {STEM+'.utoc': bytes(index), STEM+'.ucas': bytes(result)}


def indoor_variant(centered):
    """Apply indoor centering and zoom only to the verified centered containers."""
    toc, cas = centered[STEM+'.utoc'], centered[STEM+'.ucas']
    check(sha256(toc).hexdigest() == '18e526110c05a0213d66f45a287915ac8beabc7fb517d9c474b7672d23853bcb'
          and sha256(cas).hexdigest() == 'd62288715865c58e88fcab76788d1c35987ebd7555b28b87013b3877394e1a41',
          'Unexpected centered camera source')
    index, result = bytearray(toc), bytearray(cas)
    edited = set()
    for asset in assets(toc, cas):
        if asset.label.endswith(('VehicleHorse', 'VehicleRaceHorse')):
            continue
        states = asset.states((INDOOR, FOOT[0]))
        room, walk = states[INDOOR], states[FOOT[0]]
        zoom, ground = (asset.fields(state['ZoomCfg']) for state in (room, walk))
        observe, outside = (asset.fields(state['ObserveCfg']) for state in (room, walk))
        check(asset.name(room['ActivationFlag'].start) == 'ECameraContextSwitchFlag::ECSF_IN_INDOOR'
              and asset.name(zoom['ZoomTag'].start) == 'Interior'
              and asset.name(ground['ZoomTag'].start) == 'Ground'
              and cas[zoom['bZoomEnabled'].start-1] == 0 and cas[ground['bZoomEnabled'].start-1] == 16
              and unpack(cas, zoom['ZoomCurve'], 'i') == (0,)
              and unpack(cas, ground['ZoomCurve'], 'i')[0] < 0, 'Unknown indoor zoom setup')
        # References are local to a character package. Keep the existing Interior
        # zoom group and let Observe take over at the close end as it does outside.
        boolean(result, zoom['bZoomEnabled'], True)
        set_value(result, zoom['ZoomMidValue'], struct.pack('<f', 0.5))
        set_value(result, zoom['ZoomCurve'], cas[ground['ZoomCurve'].span()])
        set_value(result, observe['ZoomEnterThreshold'], cas[outside['ZoomEnterThreshold'].span()])
        side = asset.fields(room['SocketYCollisionOffsetCfg'])
        boolean(result, side['bEnableSocketYOffset'], False)

        # The dormant slots have 0.5 and 4 unit probes. Carry over the active
        # indoor wall probe and this character's height at all three distances.
        # Keep the existing instant wall push and the separate Observe camera.
        default = asset.fields(room['DefaultCamera'])
        for tag, distance in zip((zoom['CloseCamera'], zoom['MidCamera'], room['DefaultCamera']),
                                 (120, 150, 180), strict=True):
            shot = asset.fields(tag)
            check(unpack(cas, shot['SpringLength'], 'f') == (150,)
                  and cas[shot['bProbeInstantPushIn'].start-1] == 16, 'Unexpected indoor camera')
            for key in ('CollisionProbeSize', 'ActorOffset', 'SocketOffset', 'DefaultFOV'):
                set_value(result, shot[key], cas[default[key].span()])
            center(asset, result, shot)
            clear_map(result, shot['ArmLengthModifyCurves'])
            set_value(result, shot['SpringLength'], struct.pack('<f', distance))
        edited.add(asset.label)
    check(len(edited) == 23, 'Incomplete indoor character set')
    list(chunks(index, result, refresh=True))
    return {STEM+'.utoc': bytes(index), STEM+'.ucas': bytes(result)}
