"""Optional ten downward 3 mm LEDs, Spark 7.6.

Keep the original 3.56 mm bores and flange seats. Apply modify_shell once
after cutting the bores. No inserts or loose parts. With power disconnected,
dry-fit one actual LED first. Insert lens first from inside the empty chassis
and push on the flange, not the leads. Stop if the body binds. A loose or
overly tight fit requires tuning CRUSH and reprinting, not forcing the LED.

Three tapered, locally compressible ridges per bore, not flexures in silk.
Nominal diametral throat 2.92 mm (0.04 mm radial interference at each peak).
Retention, release force, and dimensional variation require a physical test.
"""
import manifold3d as m

CRUSH = .04
LED_R = 1.50
RIB_R = .48


def _ribs(extra=0.):
    # Full-height contact from z=1.48 to z=2.56. Taper both ends at 45
    # degrees; leave the top entry and the first layers of the bore open.
    # The centre sits in the wall even at the ends of the tapered rib.
    r = RIB_R + extra
    profile = m.Manifold.cylinder(.36, r-.36, r, quality=32)
    profile += m.Manifold.cylinder(1.08, r, quality=32).translate((0, 0, .36))
    profile += m.Manifold.cylinder(.36, r, r-.36, quality=32).translate((0, 0, 1.44))
    profile = profile.translate((LED_R-CRUSH+RIB_R, 0, 1.12))
    return m.Manifold.batch_boolean(
        [profile.rotate((0, 0, a)) for a in (0, 120, 240)], m.OpType.Add)


def modify_shell(shell):
    from model import points
    rib = _ribs()
    return m.Manifold.batch_boolean(
        [shell] + [rib.translate((x, y, 0)) for x, y in points], m.OpType.Add)


def downlights(raw=False):
    """Installed contact approximation or raw, uncompressed gauge cylinders.

    The installed envelope excludes only the three contact zones, with a
    0.01 mm numerical margin. In practice the plastic ridge yields, not the
    lamp. Always check raw=True separately to quantify the press fit.
    """
    from model import pin, points
    lamp = pin(LED_R, 5.4).translate((0, 0, -1.4)) + pin(1.9, 1.).translate((0, 0, 4.))
    if not raw:
        lamp -= _ribs(.01)
    return [lamp.translate((x, y, 0)) for x, y in points]


def check(shell):
    """Prove all nominal clashes are at ribs, neither flanges nor neighbours."""
    from model import pin, points
    ribs = _ribs()
    raw, seated = downlights(True), downlights()
    assert len(points) == len(raw) == len(seated) == 10
    volumes = []
    for (x, y), lamp, fit in zip(points, raw, seated):
        overlap = lamp ^ shell
        expected = lamp ^ ribs.translate((x, y, 0))
        assert abs((fit ^ shell).volume()) < 1e-6
        assert abs((overlap - expected).volume()) < 1e-6
        assert abs((expected - overlap).volume()) < 1e-6
        assert len(overlap.decompose()) == 3
        assert 0.001 < overlap.volume() < 0.08
        # Straight drop with an empty chassis. Do not place the rear-right
        # lamp directly beneath the horizontal power-indicator sleeve.
        sweep = pin(LED_R, 37).translate((x, y, -1.4)) + pin(1.9, 30).translate((x, y, 4.))
        obstacle = (sweep ^ shell) - ribs.translate((x, y, 0))
        assert abs(obstacle.volume()) < 1e-6, ((x, y), obstacle.bounding_box())
        volumes.append(overlap.volume())
    print('Downlights: straight insertion clear, 3 contacts each, %.2f mm nominal radial press, '
          '%.4f–%.4f mm³ overlap per LED' % (CRUSH, min(volumes), max(volumes)))


if __name__ == '__main__':
    from model import build_chassis
    check(modify_shell(build_chassis()[0][2]))
