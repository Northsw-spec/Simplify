"""Pure-Python, deterministic EEVEE golden-image quality comparisons.

All RGBA inputs contain 8-bit components ordered R,G,B,A; callers are
responsible for consistent resolution, render settings and color management.
Use the same white-background composite and alpha threshold for reference,
baseline and candidate. Image quality is multidimensional: never treat RGB
MAE improvement as proof of a silhouette improvement.
"""


def _validate_rgba(data):
    if len(data) % 4:
        raise ValueError('RGBA buffer length must be a multiple of four')
    if not data:
        raise ValueError('RGBA buffer must contain at least one pixel')
    return len(data) // 4


def _composite(value, alpha):
    """White-background color in 0..255, using straight RGBA components."""
    return (value * alpha) / 255.0 + (255 - alpha)


def compare_rgba(reference, actual, *, alpha_threshold=128):
    """Return white-composite RGB MAE and strict alpha-mask IoU.

    MAE is in 8-bit RGB levels (0..255), lower is better. IoU is in [0,1],
    higher is better. Count missing and additional foreground pixels too.
    """
    size = _validate_rgba(reference)
    if size != _validate_rgba(actual):
        raise ValueError('Images must have identical dimensions')
    if not isinstance(alpha_threshold, int) or isinstance(alpha_threshold, bool) or not 1 <= alpha_threshold <= 255:
        raise ValueError('alpha_threshold must be an integer in [1,255]')
    color_error=0.0
    intersection=union=missing=extra=foreground_ref=foreground_actual=0
    for i in range(0,4*size,4):
        a_ref=reference[i+3]
        a_out=actual[i+3]
        ref_covered=a_ref>=alpha_threshold
        out_covered=a_out>=alpha_threshold
        intersection+=ref_covered and out_covered
        union+=ref_covered or out_covered
        missing+=ref_covered and not out_covered
        extra+=out_covered and not ref_covered
        foreground_ref+=ref_covered
        foreground_actual+=out_covered
        for k in (0,1,2):
            color_error+=abs(_composite(reference[i+k],a_ref) - _composite(actual[i+k],a_out))
    return {
        'rgb_mae':color_error / (3*size),
        'silhouette_iou':intersection / union if union else 1.0,
        'missing_pixels':int(missing),
        'extra_pixels':int(extra),
        'reference_foreground_pixels':int(foreground_ref),
        'actual_foreground_pixels':int(foreground_actual),
    }


def regression_reasons(baseline, candidate, *, rgb_tolerance=0.0, iou_tolerance=0.0):
    """Check that neither RGB MAE nor silhouette IoU regresses.

    A caller may allow measured numerical noise with explicit tolerances;
    it must not silently trade silhouette quality for color quality.
    """
    if rgb_tolerance<0 or iou_tolerance<0:
        raise ValueError('tolerances cannot be negative')
    reasons=[]
    if candidate['rgb_mae']>baseline['rgb_mae']+rgb_tolerance:
        reasons.append('RGB MAE increased')
    if candidate['silhouette_iou']<baseline['silhouette_iou']-iou_tolerance:
        reasons.append('silhouette IoU decreased')
    return reasons


def temporal_residual_mae(reference_previous, reference_next,
                          proxy_previous, proxy_next):
    """Measure unexplained inter-frame RGB changes after white compositing.

    This is NOT a frame-to-frame optical-flow or temporal re-projection test;
    it quantifies proxy frame differences beyond the source's same-pixel
    differences for matched camera poses and identical render settings.
    Lower values mean fewer excess image-space changes.
    """
    size=_validate_rgba(reference_previous)
    for buffer in (reference_next,proxy_previous,proxy_next):
        if _validate_rgba(buffer)!=size:
            raise ValueError('Frame buffers must share dimensions')
    error=0.0
    for i in range(0,4*size,4):
        for k in (0,1,2):
            delta_reference=(_composite(reference_next[i+k],reference_next[i+3]) -
                             _composite(reference_previous[i+k],reference_previous[i+3]))
            delta_proxy=(_composite(proxy_next[i+k],proxy_next[i+3]) -
                         _composite(proxy_previous[i+k],proxy_previous[i+3]))
            error+=abs(delta_proxy-delta_reference)
    return error/(3*size)



def midpoint_visible_rgba_mae(previous, middle, following):
    """Visible temporal second difference for THREE equally spaced RGBA8 frames.

    Straight RGB values under fully transparent pixels are invisible; raw
    subtraction of those colors creates false 'snapping' results. Multiply
    color by alpha before temporal comparison and measure alpha changes on
    their own. Report both the average and per-pixel extreme values.

    This is image-space motion evidence, NOT a proof of 360-degree P0
    acceptance: blur may reduce error and real disocclusion requires manual
    visual examination. Use the same camera pose/timing for source/proxy.
    """
    size = _validate_rgba(middle)
    if _validate_rgba(previous) != size or _validate_rgba(following) != size:
        raise ValueError('Three temporal image buffers must share dimensions')
    color_error = 0.0
    alpha_error = 0.0
    pixel_errors = []
    for i in range(0,4*size,4):
        al = previous[i+3]/255.0
        am = middle[i+3]/255.0
        ar = following[i+3]/255.0
        color_pixel = sum(
            abs(middle[i+k]*am - 0.5*(previous[i+k]*al +
                                     following[i+k]*ar))
            for k in range(3)
        )
        alpha_pixel = abs(middle[i+3] -
                          0.5*(previous[i+3]+following[i+3]))
        color_error += color_pixel
        alpha_error += alpha_pixel
        pixel_errors.append((color_pixel+alpha_pixel)/4.0)
    pixel_errors.sort()
    return {
        'premultiplied_rgb_mae': color_error/(3*size),
        'alpha_mae': alpha_error/size,
        'visible_rgba_mae': (color_error+alpha_error)/(4*size),
        'peak_pixel_rgba_mae': pixel_errors[-1],
        'p999_pixel_rgba_mae': pixel_errors[int(0.999*(size-1))],
    }



def visible_frame_difference(previous, following):
    """First-order visible frame motion (RGBA8), excluding invisible RGB.

    This complements (rather than replaces) the temporal second-difference
    snap test. A completely frozen impostor can have a PERFECT midpoint
    score even while the actual Suzanne image changes appreciably.

    White-composite RGB/alpha differences are explicitly not optical flow.
    Under normal camera motion, antialiasing and view occlusion change these
    metrics too; do not infer correct motion from a single ratio.
    """
    size = _validate_rgba(previous)
    if _validate_rgba(following) != size:
        raise ValueError('Temporal frames must share dimensions')
    color_error = 0.0
    alpha_error = 0.0
    for i in range(0,4*size,4):
        before = previous[i+3]/255.0
        after = following[i+3]/255.0
        color_error += sum(
            abs(following[i+k]*after - previous[i+k]*before)
            for k in range(3)
        )
        alpha_error += abs(following[i+3]-previous[i+3])
    return {
        'premultiplied_rgb_mae':color_error/(3*size),
        'alpha_mae':alpha_error/size,
        'visible_rgba_mae':(color_error+alpha_error)/(4*size),
    }


def motion_retention(reference_a, reference_b, proxy_a, proxy_b,
                     *, minimum_reference_motion=.05):
    """Compare visible motion energy in matched source/proxy frame pairs.

    Motion ratio 0 when an impostor is frozen despite a changing source;
    a ratio near 1 means nonzero change of similar magnitude, NOT proof
    that it changes in the right direction (use temporal_residual_mae).
    When source motion is below the calibrated quantization floor,
    ratio is undefined (None), not a false PASS.
    """
    if minimum_reference_motion <= 0:
        raise ValueError('minimum_reference_motion must be positive')
    source = visible_frame_difference(reference_a,reference_b)
    proxy = visible_frame_difference(proxy_a,proxy_b)
    if _validate_rgba(reference_a) != _validate_rgba(proxy_a):
        raise ValueError('Reference/proxy frame dimensions differ')
    amount = source['visible_rgba_mae']
    return {
        'reference_visible_motion':amount,
        'proxy_visible_motion':proxy['visible_rgba_mae'],
        'motion_ratio':(proxy['visible_rgba_mae']/amount
                        if amount >= minimum_reference_motion else None),
        'enough_reference_motion':amount>=minimum_reference_motion,
    }
