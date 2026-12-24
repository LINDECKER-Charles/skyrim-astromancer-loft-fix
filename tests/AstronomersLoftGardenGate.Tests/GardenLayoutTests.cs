using Noggog;

namespace AstronomersLoftGardenGate.Tests;

/// <summary>
/// Clearances along the wall, from the bounds of the vanilla meshes: opening of WRFenceStrGate01 from -35 to 41, posts
/// from -52 to 57; column of WRFenceBaseSupport01, 47 on each side.
/// </summary>
public sealed class GardenLayoutTests
{
    private const double NorthPillarAlong = 70;
    private const double PillarHalfWidth = 47 * 1.1;

    /// <summary>South end of JK's stone wall once the panel in front of the loft is gone.</summary>
    private const double NextWallAlong = -181;

    /// <summary>Lengths of RoadChunkL01 and RoadChunkL02, laid across the wall.</summary>
    private static readonly double[] SlabLengths = [501 * GardenLayout.SlabScale, 399 * GardenLayout.SlabScale];

    private static double Gate(double local) => GardenLayout.GateAlong + (local * GardenLayout.GateScale);

    [Fact]
    public void Opening_is_wider_than_a_character()
    {
        // The collision capsule of a humanoid is under 50 units wide.
        Assert.True(Gate(41) - Gate(-35) > 80);
    }

    [Fact]
    public void Both_posts_meet_a_pillar()
    {
        Assert.InRange(Gate(57), NorthPillarAlong - PillarHalfWidth, NorthPillarAlong + PillarHalfWidth);
        Assert.InRange(Gate(-52), GardenLayout.SouthPillarAlong - PillarHalfWidth, GardenLayout.SouthPillarAlong + PillarHalfWidth);
    }

    [Fact]
    public void Pillars_leave_the_opening_free()
    {
        Assert.True(NorthPillarAlong - PillarHalfWidth > Gate(41));
        Assert.True(GardenLayout.SouthPillarAlong + PillarHalfWidth < Gate(-35));
    }

    [Fact]
    public void South_pillar_closes_the_gap_to_the_next_wall()
    {
        Assert.InRange(NextWallAlong, GardenLayout.SouthPillarAlong - PillarHalfWidth, GardenLayout.SouthPillarAlong + PillarHalfWidth);
    }

    [Fact]
    public void Navmesh_cuts_leave_the_opening_free()
    {
        Assert.True(Along(GardenLayout.NorthCut) - (GardenLayout.NorthCut.Length / 2) > Gate(41));
        Assert.True(Along(GardenLayout.SouthCut) + (GardenLayout.SouthCut.Length / 2) < Gate(-35));
    }

    /// <summary>Ground of WRArcadiaBase01 on the way to the door, facing the origin of the wall: distance across, height.</summary>
    public static readonly TheoryData<double, double> Ground = new()
    {
        { 80, -3393 }, { 40, -3388 }, { 0, -3382 }, { -40, -3378 }, { -80, -3373 }, { -120, -3370 }, { -160, -3368 },
    };

    [Theory]
    [MemberData(nameof(Ground))]
    public void Paving_follows_the_ground(double across, double ground)
    {
        var point = GardenLayout.At(0, across, 0);
        var under = GardenLayout.Paving.Zip(SlabLengths).Where(s => Math.Abs(Across(s.First.Position) - across) < s.Second / 2).ToList();

        Assert.NotEmpty(under);
        // Above the ground, but too low to be a step.
        Assert.All(under, s => Assert.InRange(TopAt(s.First, point) - ground, 0, 8));
    }

    [Fact]
    public void Path_rocks_stay_under_the_ground()
    {
        // RockPileM01 at the scale of the reference: its top is 29 units over its origin. Lowest point of WRArcadiaBase01: -3415.
        Assert.True(GardenLayout.Buried[GardenLayout.PathRocks] + 29 < -3415);
    }

    [Fact]
    public void Paving_runs_from_the_street_to_the_doorstep()
    {
        var (gate, door) = (GardenLayout.Paving[0], GardenLayout.Paving[1]);
        var (gateHalf, doorHalf) = (SlabLengths[0] / 2, SlabLengths[1] / 2);

        Assert.True(Across(gate.Position) + gateHalf > 100, "stops before the street");
        Assert.True(Across(gate.Position) - gateHalf < Across(door.Position) + doorHalf, "has a gap");
        Assert.True(Across(door.Position) - doorHalf < -160, "stops before the door");
    }

    [Fact]
    public void New_references_use_distinct_light_form_ids()
    {
        var ids = GardenLayout.NewPieces.Select(p => p.Key).Append(GardenLayout.SouthCut.Key).ToList();

        Assert.Equal(ids.Count, ids.Distinct().Count());
        Assert.All(ids, k => Assert.InRange(k.ID, 0x800u, 0xFFFu));
        Assert.All(ids, k => Assert.Equal(PatchInfo.Key, k.ModKey));
    }

    /// <summary>Height of the flat top of a slab at a point of the garden.</summary>
    private static double TopAt(NewPiece slab, P3Float point)
    {
        // Up axis after the turns around Z, Y, then X, all clockwise.
        var (sinX, cosX) = Math.SinCos(slab.Rotation.X);
        var (sinY, cosY) = Math.SinCos(slab.Rotation.Y);
        var (east, north, up) = (-sinY, cosY * sinX, cosY * cosX);
        return slab.Position.Z - (((east * (point.X - slab.Position.X)) + (north * (point.Y - slab.Position.Y))) / up);
    }

    private static double Along(NavmeshCut cut) => Distance(cut.Position, GardenLayout.At(1, 0, 0));

    private static double Across(P3Float position) => Distance(position, GardenLayout.At(0, 1, 0));

    /// <summary>Distance from the origin of the wall, in the direction of a point one unit away from it.</summary>
    private static double Distance(P3Float position, P3Float unit)
    {
        var origin = GardenLayout.At(0, 0, 0);
        return ((position.X - origin.X) * (unit.X - origin.X)) + ((position.Y - origin.Y) * (unit.Y - origin.Y));
    }
}
