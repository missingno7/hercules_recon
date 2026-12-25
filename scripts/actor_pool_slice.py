"""Bounded test projections of the shared actor pool unit, src/shared/actor_pools.cpp (its ENG1 form)."""
import unit_slice
from env import ROOT

SOURCE = ROOT / 'src/shared/actor_pools.cpp'


def write(output, keep):
    """Write output/actor_pools_fixture.cpp; see unit_slice.write."""
    return unit_slice.write(SOURCE, output, keep)
