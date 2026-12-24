"""A jukebox under a chest: a stopped disc joins the playlist (`JukeboxBlockEntity.tickWithRecord` and
`tickWithoutRecord`), and `playlist_position` is saved, kept without the disc and cleared when no disc follows."""

GROUP = 'jukebox playlist'

SCORE = 'jukebox_playlist'
CAT, THIRTEEN, BLOCKS = 'music_disc_cat', 'music_disc_13', 'music_disc_blocks'


def cases(cmd, setup):
    x0, y, z = 7280, 250, 7280
    chunks = [[(x0 >> 4) + dx, (z >> 4) + dz] for dx in range(-2, 3) for dz in range(-2, 3)]

    def disc(name):
        return f'{{id:"minecraft:{name}",count:1}}'

    def has(pos, path, expected):
        """Whether the block entity at `pos` has `path`."""
        return [*setup(f'/scoreboard players set #found {SCORE} 0'),
                cmd(f'/execute if data block {pos} {path} run scoreboard players set #found {SCORE} 1'),
                cmd(f'/scoreboard players get #found {SCORE}', expect_result=int(expected))]

    def position(pos, expected):
        if expected is None:
            return has(pos, 'playlist_position', False)
        return [*has(pos, 'playlist_position', True),
                cmd(f'/execute store result score #position {SCORE} run data get block {pos} playlist_position'),
                cmd(f'/scoreboard players get #position {SCORE}', expect_result=expected)]

    def record(pos, name, playing):
        held = f'RecordItem{{id:"minecraft:{name}"}}' if name else 'RecordItem'
        return [*has(pos, held, name is not None), *has(pos, 'ticks_since_song_started', playing)]

    def jukebox(pos, name=None, saved=None):
        fields = [f'RecordItem:{disc(name)}'] if name else []
        if saved is not None:
            fields.append(f'playlist_position:{saved}')
        return setup(f'/setblock {pos} jukebox[has_record={"true" if name else "false"}]{{{",".join(fields)}}}')

    def chest(x, *discs):
        items = ','.join(f'{{Slot:{slot}b,id:"minecraft:{name}",count:1}}' for slot, name in discs)
        return setup(f'/setblock {x} {y + 1} {z} chest{{Items:[{items}]}}')

    wait = {'op': 'tick', 'n': 5}
    absent, saved, silent, playlist, replay, cleared = (f'{x0 + 2 * n} {y} {z}' for n in range(6))
    above = f'{x0 + 6} {y + 1} {z}'
    ops = [*setup(f'/forceload add {x0} {z}'), {'op': 'wait_chunks', 'chunks': chunks},
           *setup(f'/scoreboard objectives add {SCORE} dummy')]
    # Without a container the position is only saved, and nothing starts.
    ops += [*jukebox(absent), *jukebox(saved, saved=4), *jukebox(silent, CAT, 4), wait,
            *position(absent, None), *position(saved, 4), *position(silent, 4), *record(silent, CAT, False)]
    ops += [cmd(f'/item replace block {silent} container.0 with air'), wait,
            *record(silent, None, False), *position(silent, 4)]
    # The stopped disc trades places with the chest's first one.
    ops += [*jukebox(playlist, CAT), *chest(x0 + 6, (0, THIRTEEN), (2, BLOCKS)), wait,
            *record(playlist, THIRTEEN, True), *position(playlist, 0),
            *has(above, f'Items[{{Slot:0b,id:"minecraft:{CAT}"}}]', True)]
    # Taking it out keeps the position: the disc after it plays, not the first one again.
    ops += [cmd(f'/item replace block {playlist} container.0 with air'), wait,
            *record(playlist, BLOCKS, True), *position(playlist, 2),
            *has(above, f'Items[{{Slot:0b,id:"minecraft:{CAT}"}}]', True), *has(above, 'Items[{Slot:2b}]', False)]
    # No disc to follow: the position goes, and only a record plays again.
    ops += [*jukebox(replay, CAT, 4), *chest(x0 + 8), *jukebox(cleared, saved=4), *chest(x0 + 10), wait,
            *record(replay, CAT, True), *position(replay, None),
            *record(cleared, None, False), *position(cleared, None)]
    # `strict` spills neither the discs nor the chests.
    return [*ops, *setup(*(f'/setblock {x0 + 2 * n} {at} {z} air strict' for n in range(6) for at in (y, y + 1)),
                         f'/scoreboard objectives remove {SCORE}', f'/forceload remove {x0} {z}')]
