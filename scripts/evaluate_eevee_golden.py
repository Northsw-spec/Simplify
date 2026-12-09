"""Compare EEVEE golden PNG renders; optional strict dual-metric regression.

Pure-image quality gate (no bpy): needs Pillow for PNG decoding.
Example:
  python scripts/evaluate_eevee_golden.py --reference reference_dir \
      --candidate proxy_dir --baseline previous_proxy_dir \
      --views diagonal reverse above side --strict

Image names follow original_<view>.png and single_<view>.png.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('simplify_eevee_quality_metrics',
    ROOT/'simplify'/'quality_metrics.py')
metrics_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics_module)
compare_rgba=metrics_module.compare_rgba
regression_reasons=metrics_module.regression_reasons
temporal_residual_mae=metrics_module.temporal_residual_mae


def load_png(path):
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit('Pillow is required to decode golden PNGs: pip install Pillow') from exc
    with Image.open(path) as im:
        return im.size,im.convert('RGBA').tobytes()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--views',nargs='+',default=['diagonal','reverse','above','side'])
    parser.add_argument('--strict',action='store_true',help='fail on either color or silhouette regression')
    parser.add_argument('--temporal',action='store_true',help='compute diagnostic only for consecutive camera poses')
    parser.add_argument('--rgb-tolerance',type=float,default=0)
    parser.add_argument('--iou-tolerance',type=float,default=0)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(argv)
    summary={'views':{},'failed_views':[],'scene':'EEVEE image-space comparison'}
    pairs=[]
    for key in args.views:
        dimensions,reference=load_png(args.reference/('original_'+key+'.png'))
        dims2,candidate=load_png(args.candidate/('single_'+key+'.png'))
        if dimensions!=dims2:raise ValueError('resolution mismatch for '+key)
        metrics=compare_rgba(reference,candidate)
        item={'candidate':metrics}
        if args.baseline:
            dims3,baseline=load_png(args.baseline/('single_'+key+'.png'))
            if dims3!=dimensions:raise ValueError('baseline resolution mismatch for '+key)
            before=compare_rgba(reference,baseline)
            item['baseline']=before
            item['regressions']=regression_reasons(before,metrics,
                rgb_tolerance=args.rgb_tolerance,iou_tolerance=args.iou_tolerance)
            if item['regressions']:summary['failed_views'].append(key)
        summary['views'][key]=item
        pairs.append((reference,candidate))
    if args.temporal:
        # Only valid when --views names consecutive poses on one camera path.
        # No optical flow or object-space correspondence is implied.
        summary['consecutive_view_residual']={
            args.views[i]+'->'+args.views[i+1]:temporal_residual_mae(
                pairs[i][0],pairs[i+1][0],pairs[i][1],pairs[i+1][1])
            for i in range(len(pairs)-1)
        }
    result=json.dumps(summary,ensure_ascii=False,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(result+'\n',encoding='utf-8')
    print(result)
    return 2 if args.strict and summary['failed_views'] else 0


if __name__=='__main__':raise SystemExit(main())
