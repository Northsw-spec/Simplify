"""Independent R1 P0 checks: one physical quad, no renderer/atlas assumptions."""
import importlib.util
import itertools
import math
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "simplify" / "single_plane_basis.py"
spec = importlib.util.spec_from_file_location("single_plane_basis", path)
basis = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = basis
spec.loader.exec_module(basis)

CORNERS = tuple(itertools.product((-.5,.5), repeat=3))


def meridian(degrees):
    t = math.radians(degrees)
    b = (math.cos(t), 0.0, math.sin(t))
    r = (0.0, 1.0, 0.0)
    u = (-math.sin(t), 0.0, math.cos(t))
    c = tuple(4.0*v for v in b)
    return c, r, u, b


def longitude(degrees):
    t = math.radians(degrees)
    b = (math.cos(t), math.sin(t), 0.0)
    r = (-math.sin(t), math.cos(t), 0.0)
    u = (0.0, 0.0, 1.0)
    c = tuple(4*v for v in b)
    return c, r, u, b


class OnePhysicalPlaneTests(unittest.TestCase):
    def assert_covers(self, bounds, center, pose, projection="PERSP", margin=0.025):
        c, r, u, b = pose
        frame = basis.cover_source_with_one_plane(
            bounds, center, c, r, u, b, projection=projection, margin=margin)
        self.assertEqual(len(frame.corners), 4)
        self.assertGreater(frame.half_width, 0)
        self.assertGreater(frame.half_height, 0)
        for point in bounds:
            x,y = basis.screen_projection(point, c,r,u,b,frame.depth,projection)
            self.assertLessEqual(abs(x-frame.source_screen_center[0]),
                                 frame.half_width+1e-9)
            self.assertLessEqual(abs(y-frame.source_screen_center[1]),
                                 frame.half_height+1e-9)
        self.assertTrue(math.isfinite(frame.half_width))
        return frame

    def test_perspective_proof_full_360(self):
        for degrees in range(0,361,5):
            self.assert_covers(CORNERS,(0,0,0),longitude(degrees))
            self.assert_covers(CORNERS,(0,0,0),meridian(degrees))

    def test_orthographic_not_distance_scaled(self):
        a=self.assert_covers(CORNERS,(0,0,0),longitude(0),"ORTHO")
        self.assertAlmostEqual(a.half_width,.5*1.025)
        b=self.assert_covers(CORNERS,(0,0,0),longitude(90),"ORTHO")
        self.assertAlmostEqual(a.half_width,b.half_width,places=7)

    def test_eye_space_offaxis_and_nonuniform_mirrored_object(self):
        world_bounds=tuple(((-1.3*x+.3), .6*y-.25, 1.5*z+.2)
                           for x,y,z in CORNERS)
        center=(.3,-.25,.2)
        c,r,u,b=meridian(34)
        c=tuple(c[i]+center[i] for i in range(3))
        self.assert_covers(world_bounds,center,(c,r,u,b))

    def test_roll_full_circle_preserves_bounded_coverage(self):
        for degrees in range(0,361,5):
            t=math.radians(degrees)
            c=(0,0,4)
            r=(math.cos(t),math.sin(t),0)
            u=(-math.sin(t),math.cos(t),0)
            self.assert_covers(CORNERS,(0,0,0),(c,r,u,(0,0,1)))

    def test_through_both_poles_no_basis_or_corner_jump(self):
        for pole in (90,270):
            frames=[]
            for degree in (pole-.1,pole-.05,pole,pole+.05,pole+.1):
                frame=self.assert_covers(CORNERS,(0,0,0),meridian(degree))
                frames.append(frame)
            for before,after in zip(frames,frames[1:]):
                maximum=max(math.dist(a,b) for a,b
                            in zip(before.corners,after.corners))
                self.assertLess(maximum,.02,
                                ("unexpected physical plane snap",pole,maximum))
            self.assertAlmostEqual(frames[0].half_width,
                                   frames[-1].half_width,places=3)

    def test_near_clip_rejects_nonrepresentable_view(self):
        c,r,u,b=meridian(0)
        with self.assertRaisesRegex(ValueError,"near"):
            basis.cover_source_with_one_plane(CORNERS,(0,0,0),
                (.51,0,0),r,u,b,near_clip=.1)
        with self.assertRaisesRegex(ValueError,"near"):
            basis.cover_source_with_one_plane(CORNERS,(0,0,0),
                (.02,0,0),r,u,b,near_clip=.1)
        with self.assertRaisesRegex(ValueError,"near"):
            basis.screen_projection((1,0,0),(.5,0,0),r,u,b,1.0,
                                    near_clip=.1)

    def test_axes_and_projections_must_be_physically_valid(self):
        c,r,u,b=meridian(0)
        for bad in ((r,r,b), (r,u,tuple(-v for v in b)),
                    ((1,0,0),u,b)):
            with self.assertRaises(ValueError):
                basis.cover_source_with_one_plane(CORNERS,(0,0,0),
                                                  c,*bad)
        with self.assertRaises(ValueError):
            basis.cover_source_with_one_plane(CORNERS,(0,0,0),c,r,u,b,
                                              projection="FISHEYE")
        with self.assertRaises(ValueError):
            basis.cover_source_with_one_plane(CORNERS,(0,0,0),c,r,u,b,
                                              margin=float('nan'))

    def test_oblique_center_does_not_assume_center_camera_axis(self):
        c,r,u,b=longitude(45)
        center=(.2,.1,.07)
        self.assert_covers(CORNERS,center,(c,r,u,b))

    def test_coverage_is_not_surface_reconstruction(self):
        frame=self.assert_covers(CORNERS,(0,0,0),longitude(45))
        # Deliberately only physical rectangle + plane depth, never a false
        # promise of six-face alpha, XYZ hit, color, shadow or disocclusion.
        self.assertFalse(hasattr(frame,'sampled_alpha'))
        self.assertFalse(hasattr(frame,'hit_surface'))


if __name__ == '__main__':
    unittest.main()
