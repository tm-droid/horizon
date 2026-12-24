"""Item functions read their number providers: `limit_count`, `set_count`, `set_damage`, `set_enchantments`."""

GROUP = 'item function number providers'


def cases(cmd, setup):
    """`IntLimit.clamp`, `SetItemCountFunction.run`, `SetItemDamageFunction.run` and `SetEnchantmentsFunction.run`
    evaluate a provider written inline, as an object or nested in another; one that divides by zero reads as 0
    (`ContextIntProvider.getInt`, `ContextFloatProvider.getFloat`)."""
    target = 'entity @s weapon.mainhand'
    selected = '/data get entity @s SelectedItem'

    def modified(item, function, path, expected):
        return [cmd(f'/item replace {target} with minecraft:{item}'),
                cmd(f'/item modify {target} {function}', expect_result=1),
                cmd(f'{selected}{path}', expect_result=expected)]

    def constant(value):
        return f'{{type:"minecraft:constant",value:{value}}}'

    add = '{type:"minecraft:add",inputs:[1,1]}'
    ops = setup('/clear @s')
    for limit, count in [('{max:3}', 3), ('{min:20}', 20), (f'{{max:{constant(3)}}}', 3),
                         (f'{{min:{constant(20)}}}', 20), ('{min:20,max:5}', 20)]:
        function = f'{{type:"minecraft:limit_count",limit:{limit}}}'
        ops += modified('stone 10', function, '.count', count)
        ops += [cmd('/loot give @s loot {pools:[{rolls:1,entries:[{type:"minecraft:item",name:"minecraft:diamond",'
                    f'modifier:[{{type:"minecraft:set_count",count:10}},{function}]}}]}}]}}'),
                cmd('/clear @s minecraft:diamond', expect_result=count)]
    ops += [cmd(f'/item replace {target} with minecraft:stone 10'),
            cmd(f'/item modify {target} {{type:"minecraft:limit_count",limit:'
                '{max:{type:"minecraft:div",left:1,right:0}}}'),
            cmd(f'/execute if items {target} *')]
    for provider in ['2', constant(2), add, f'{{type:"minecraft:uniform",min:{add},max:{constant(2)}}}']:
        ops += modified('stone 10', f'{{type:"minecraft:set_count",count:{provider}}}', '.count', 2)
        ops += modified('iron_sword', '{type:"minecraft:set_enchantments",enchantments:'
                        f'{{"minecraft:sharpness":{provider}}}}}',
                        '.components."minecraft:enchantments"."minecraft:sharpness"', 2)
    for provider, damage in [('0.5', 125), (constant(0.5), 125),
                             (f'{{type:"minecraft:uniform",min:{constant(0.5)},max:{constant(0.5)}}}', 125),
                             ('{type:"minecraft:mul",inputs:[0.5,1.0]}', 125),
                             ('{type:"minecraft:div",left:1.0,right:0.0}', 250)]:
        ops += modified('iron_sword', f'{{type:"minecraft:set_damage",damage:{provider}}}',
                        '.components."minecraft:damage"', damage)
    return ops + setup('/clear @s')
