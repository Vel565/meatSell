"""Рендер картинок продукции в PNG.

blender -b --factory-startup --python scripts/blender/render.py -- <папка> [имена через запятую]
Имена подвешенных продуктов — с приставкой hang/, например hang/rulet. Без имён рендерит всё.
Потом: node scripts/blender/webp.mjs <папка>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import meats  # noqa: E402
import deli  # noqa: E402,F401

args = sys.argv[sys.argv.index('--') + 1:]
out = os.path.abspath(args[0])
ALL = list(meats.PRODUCTS) + [f'hang/{n}' for n in meats.HANGING]
for name in args[1].split(',') if len(args) > 1 else ALL:
    if name.startswith('hang/'):
        meats.hang(name[5:])
    else:
        meats.shot(name)
    kit.render(os.path.join(out, name + '.png'))
    print('READY', name, flush=True)
