"""Quality-first depth march settings; BCON26 is not a sampling cap."""

MIN_DEPTH_STEPS = 4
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
