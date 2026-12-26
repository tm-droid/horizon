"""A data pack's enchantments whose effects leave `minecraft:` out of the names."""

import json

GROUP = 'enchantment short names'

_COST = {'base': 1, 'per_level_above_first': 0}


def _enchantment(items, slot, effects):
    return {'description': 'Short names', 'supported_items': items, 'weight': 1, 'max_level': 1,
            'min_cost': _COST, 'max_cost': _COST, 'anvil_cost': 1, 'slots': [slot], 'effects': effects}


def _damage_source(tag):
    return {'type': 'damage_source_properties', 'predicate': {'tags': [{'expected': True, 'id': tag}]}}


ENCHANTMENTS = {
    'guard': _enchantment('#enchantable/armor', 'armor', {'damage_protection': [
        {'effect': {'type': 'add', 'value': {'type': 'linear', 'base': 10, 'per_level_above_first': 1}},
         'requirements': _damage_source('#is_fall')}]}),
    'chain': _enchantment('#enchantable/armor', 'armor', {'damage_protection': [
        {'effect': {'type': 'all_of', 'effects': [{'type': 'add', 'value': 4}, {'type': 'multiply', 'factor': 3}]},
         'requirements': {'type': 'any_of', 'terms': [{'type': 'random_chance', 'chance': 1}]}}]}),
    'husk_guard': _enchantment('#enchantable/armor', 'armor', {'damage_protection': [
        {'effect': {'type': 'add', 'value': 10}, 'requirements': {
            'type': 'entity_properties', 'entity': 'this', 'predicate': {'entity_type': 'husk'}}}]}),
    'fireproof': _enchantment('#enchantable/armor', 'armor', {'damage_immunity': [
        {'effect': {}, 'requirements': _damage_source('#is_fire')}]}),
    'strong': _enchantment('#enchantable/armor', 'armor', {'attributes': [
        {'id': 'strong', 'attribute': 'max_health', 'amount': 6, 'operation': 'add_value'}]}),
    'volley': _enchantment('crossbow', 'hand', {
        'crossbow_charge_time': {'type': 'set', 'value': 0.125},
        'projectile_count': [{'effect': {'type': 'set', 'value': 4}}]}),
}


def install(world):
    root = world / 'datapacks/command-selector-fixture/data/short_names/enchantment'
    root.mkdir(parents=True, exist_ok=True)
    for name, enchantment in ENCHANTMENTS.items():
        (root / f'{name}.json').write_text(json.dumps(enchantment), encoding='utf-8')


def cases(cmd, setup):
    """`Identifier.parse` reads the names of effect components, effects, requirements, number providers, attributes,
    entity types and tags, so each may leave the namespace out."""
    ops = []
    for kind, name, damage, health in (
            ('zombie', 'guard', 'fall', 1400), ('zombie', 'guard', 'generic', 1000),
            ('zombie', 'chain', 'generic', 1480), ('husk', 'husk_guard', 'generic', 1400),
            ('zombie', 'husk_guard', 'generic', 1000), ('zombie', 'fireproof', 'in_fire', 2000),
            ('zombie', 'fireproof', 'generic', 1000), ('zombie', 'strong', 'generic', 1000)):
        target = f'@e[type=minecraft:{kind},tag=probe,limit=1]'
        ops += [cmd(f'/summon minecraft:{kind} 6.5 205 6.5 {{Tags:["probe"],NoAI:1b,NoGravity:1b,equipment:{{chest:'
                    f'{{id:"minecraft:leather_chestplate",components:{{enchantments:{{"short_names:{name}":1}}}}}}}}}}',
                    expect_result=1),
                {'op': 'tick', 'n': 2},
                cmd(f'/attribute {target} minecraft:max_health get', expect_result=26 if name == 'strong' else 20),
                cmd(f'/damage {target} 10 minecraft:{damage}'),
                cmd(f'/data get entity {target} Health 100', expect_result=health),
                *setup(f'/tp {target} 6 -400 6', f'/kill {target}')]
    ops += setup('/clear @s', '/gamemode survival @s',
                 '/item replace entity @s weapon.mainhand with minecraft:crossbow'
                 '[enchantments={"short_names:volley":1}]',
                 '/give @s minecraft:arrow 8')
    ops += [{'op': 'use_item'}, {'op': 'player_loop', 'label': 'a short volley', 'n': 3},
            cmd('/data get entity @s SelectedItem.components."minecraft:charged_projectiles"', expect_result=4),
            {'op': 'release_item'}]
    return ops + setup('/clear @s', '/gamemode creative @s')
