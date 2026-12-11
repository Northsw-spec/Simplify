"""Pure Python, quality-constrained depth sample budget selection.

This selects *offline* from actual visual test results, not theoretical GPU
speedups or a guess that more depth steps always improve quality. The strict
policy requires every named view to meet BOTH minimum silhouette IoU and
maximum RGB MAE. Returns the fewest Image Texture nodes among feasible runs.
"""

from .quality import estimated_total_texture_nodes, resolve_depth_steps


def select_depth_profile(results, min_iou, max_rgb_mae, refine_steps=3,
                         multiview_steps=0):
    """Return metrics and lowest-cost feasible depth profile, or none.

    `results` maps integer depth step budgets to a dict of per-view metrics,
    i.e. {16: {'front': {'rgb_mae': .5, 'silhouette_iou': .9}}, ...}.
    Views MUST match across profiles; partial views may hide regressions.
    """
    if not results or isinstance(results, (list, tuple)):
        raise ValueError('At least one named depth profile is required')
    for value, name in ((min_iou, 'min_iou'), (max_rgb_mae, 'max_rgb_mae')):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError('Invalid %s' % name)
    if not (0 <= min_iou <= 1) or not (0 <= max_rgb_mae <= 255):
        raise ValueError('Quality targets outside allowed bounds')
    expected_views = None
    profiles = []
    for steps, by_view in results.items():
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise ValueError('Depth steps must be integers')
        resolve_depth_steps('CUSTOM', steps)
        if not isinstance(by_view, dict) or not by_view:
            raise ValueError('Profile %d has no views' % steps)
        actual_views = frozenset(by_view)
        if expected_views is None:
            expected_views = actual_views
        elif actual_views != expected_views:
            raise ValueError('Missing or extra camera views in profile %d' % steps)
        failing = []
        view_metrics = {}
        for name, metrics in sorted(by_view.items()):
            if not isinstance(name, str) or not name:
                raise ValueError('View names must be nonempty strings')
            if not isinstance(metrics, dict):
                raise ValueError('Each view needs metric data')
            try:
                rgb = metrics['rgb_mae']
                iou = metrics['silhouette_iou']
            except KeyError as exc:
                raise ValueError('Missing quality metric in view %s' % name) from exc
            if (isinstance(rgb, bool) or not isinstance(rgb, (int,float))
                    or isinstance(iou, bool) or not isinstance(iou, (int,float))
                    or not 0 <= rgb <= 255 or not 0 <= iou <= 1):
                raise ValueError('Nonfinite or invalid quality metric in %s' % name)
            if rgb > max_rgb_mae:
                failing.append('%s: RGB %0.4f > %0.4f' % (name, rgb, max_rgb_mae))
            if iou < min_iou:
                failing.append('%s: IoU %0.4f < %0.4f' % (name, iou, min_iou))
            view_metrics[name] = {'rgb_mae': float(rgb), 'silhouette_iou': float(iou)}
        profiles.append({
            'depth_steps': steps,
            'estimated_texture_nodes': estimated_total_texture_nodes(
                steps, refine_steps, multiview_steps),
            'feasible': not failing,
            'violations': failing,
            'views': view_metrics,
            'worst_rgb_mae': max(m['rgb_mae'] for m in view_metrics.values()),
            'worst_silhouette_iou': min(m['silhouette_iou'] for m in view_metrics.values())
        })
    profiles.sort(key=lambda p: (p['estimated_texture_nodes'], p['depth_steps']))
    return {
        'constraints': {'min_iou':float(min_iou),'max_rgb_mae':float(max_rgb_mae),
                        'required_views':sorted(expected_views)},
        'recommended_depth_steps': next((p['depth_steps'] for p in profiles if p['feasible']),None),
        'profiles': profiles,
        'cost_metric': 'Image Texture node instances (not actual GPU fetch count or frame time)',
    }
