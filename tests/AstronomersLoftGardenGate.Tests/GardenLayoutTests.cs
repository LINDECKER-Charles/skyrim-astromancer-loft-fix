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

    [Fact]
    public void New_references_use_distinct_light_form_ids()
    {
        var ids = GardenLayout.NewPieces.Select(p => p.Key).Append(GardenLayout.SouthCut.Key).ToList();

        Assert.Equal(ids.Count, ids.Distinct().Count());
        Assert.All(ids, k => Assert.InRange(k.ID, 0x800u, 0xFFFu));
        Assert.All(ids, k => Assert.Equal(PatchInfo.Key, k.ModKey));
    }

    private static double Along(NavmeshCut cut)
    {
        var origin = GardenLayout.AlongWall(0, 0);
        var unit = GardenLayout.AlongWall(1, 0);
        return ((cut.Position.X - origin.X) * (unit.X - origin.X)) + ((cut.Position.Y - origin.Y) * (unit.Y - origin.Y));
    }
}
