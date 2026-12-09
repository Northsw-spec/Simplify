"""Choose lowest EEVEE depth budget meeting user-supplied quality floors.

Examples:
  python scripts/select_eevee_depth_profile.py --view diagonal front \
    --profile 16=/tmp/eevee16 --profile 24=/tmp/eevee24 \
    --profile 32=/tmp/eevee32 --min-iou .65 --max-rgb-mae .9

Requires Pillow for reading PNGs (NOT an add-on dependency). All profile
folders must contain identical original_<view>.png and single_<view>.png.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
# Import standalone modules without loading Blender-dependent simplify/__init__.
for name in ('quality','depth_profile_selection','quality_metrics'):
    path=ROOT/'simplify'/(name+'.py')
    spec=importlib.util.spec_from_file_location('simplify.'+name,path)
    if name=='quality':
        import types
        fake_pkg=types.ModuleType('simplify');fake_pkg.__path__=[str(ROOT/'simplify')]
        sys.modules['simplify']=fake_pkg
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
from simplify.depth_profile_selection import select_depth_profile
from simplify.quality_metrics import compare_rgba


def decode_image(path):
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit('Pillow needed for PNG offline comparison: pip install Pillow') from exc
    with Image.open(path) as im:
        return im.size,im.convert('RGBA').tobytes()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', action='append', required=True,
                        help='STEP=/absolute/folder/with/original_and_single_PNGs')
    parser.add_argument('--view', nargs='+', required=True,
                        help='Required views; all profiles must contain every view')
    parser.add_argument('--min-iou', type=float, required=True)
    parser.add_argument('--max-rgb-mae', type=float, required=True)
    parser.add_argument('--refine-steps', type=int, default=3)
    parser.add_argument('--multiview-steps', type=int, default=0)
    parser.add_argument('--output', type=Path)
    args=parser.parse_args(argv)
    if len(set(args.view)) != len(args.view):
        parser.error('Duplicate view name')
    results={}
    common_reference={}
    for pair in args.profile:
        step_text,sep,folder=pair.partition('=')
        if not sep or not folder:
            parser.error('Expected --profile STEPS=FOLDER')
        try: steps=int(step_text)
        except ValueError:parser.error('Invalid depth step '+step_text)
        if steps in results:
            parser.error('Duplicate depth budget '+str(steps))
        directory=Path(folder)
        by_view={}
        for view in args.view:
            size,reference=decode_image(directory/('original_'+view+'.png'))
            image_size,proxy=decode_image(directory/('single_'+view+'.png'))
            if size != image_size:
                raise ValueError('Reference/proxy dimensions disagree: '+view)
            if view in common_reference and common_reference[view]!=(size,reference):
                raise ValueError('Source image changed between profiles: '+view)
            common_reference[view]=(size,reference)
            by_view[view]=compare_rgba(reference,proxy)
        results[steps]=by_view
    result=select_depth_profile(results,args.min_iou,args.max_rgb_mae,
                                refine_steps=args.refine_steps,
                                multiview_steps=args.multiview_steps)
    rendered=json.dumps(result,ensure_ascii=False,indent=2)
    if args.output:
        args.output.parent.mkdir(exist_ok=True,parents=True)
        args.output.write_text(rendered+'\n',encoding='utf-8')
    print(rendered)
    return 0 if result['recommended_depth_steps'] is not None else 2


if __name__=='__main__':
    raise SystemExit(main())
