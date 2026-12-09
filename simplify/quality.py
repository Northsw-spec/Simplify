"""Quality-first depth march settings; BCON26 is not a sampling cap."""

MIN_DEPTH_STEPS = 4
MAX_REFINE_STEPS = 8
MAX_DEPTH_STEPS = 128
DEPTH_PRESETS = {
    'PREVIEW': 8,
    'STANDARD': 16,
    'HIGH': 32,
    'ULTRA': 64,
    'EXTREME': 96,
}


def resolve_depth_steps(profile, custom_steps):
    """Return user-requested number of march intervals."""
    if profile in DEPTH_PRESETS:
        return DEPTH_PRESETS[profile]
    if profile != 'CUSTOM':
        raise ValueError('Unknown depth quality preset: %s' % profile)
    if isinstance(custom_steps, bool) or not isinstance(custom_steps, int):
        raise ValueError('Custom depth steps must be an integer')
    if not MIN_DEPTH_STEPS <= custom_steps <= MAX_DEPTH_STEPS:
        raise ValueError('Custom depth steps must be between %d and %d' %
                         (MIN_DEPTH_STEPS, MAX_DEPTH_STEPS))
    return custom_steps


def estimated_texture_nodes(steps):
    """One color and steps+1 depth texture nodes in DEPTH_MARCH."""
    if (isinstance(steps, bool) or not isinstance(steps, int) or
            not MIN_DEPTH_STEPS <= steps <= MAX_DEPTH_STEPS):
        raise ValueError('Invalid depth step count')
    return steps + 2


def validate_refinement_steps(steps):
    """Fixed-iteration refinement is bounded to avoid runaway node graphs."""
    if isinstance(steps, bool) or not isinstance(steps, int) or not 0 <= steps <= MAX_REFINE_STEPS:
        raise ValueError('Refinement steps must be an integer between 0 and %d' % MAX_REFINE_STEPS)
    return steps


def estimated_total_texture_nodes(march_steps, refine_steps, multiview_steps=0):
    """Depth + color texture nodes, including optional three-view correction."""
    validate_refinement_steps(refine_steps)
    if (isinstance(multiview_steps, bool) or not isinstance(multiview_steps, int)
            or not 0 <= multiview_steps <= 4):
        raise ValueError('Multiview correction iterations must be 0..4')
    return estimated_texture_nodes(march_steps) + refine_steps + 3*multiview_steps
