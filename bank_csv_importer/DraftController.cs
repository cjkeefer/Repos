using FantasyDraftAssistant.Api.Data;
using FantasyDraftAssistant.Api.Services;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace FantasyDraftAssistant.Api.Controllers;

[ApiController]
[Route("api/draft")]
public class DraftController : ControllerBase
{
    private readonly FantasyDbContext _db;
    private readonly RecommendationService _recommendation;

    public DraftController(
        FantasyDbContext db,
        RecommendationService recommendation)
    {
        _db = db;
        _recommendation = recommendation;
    }

    [HttpGet("available")]
    public async Task<IActionResult> GetAvailablePlayers()
    {
        var drafted =
            await _db.DraftPicks
                .Select(x => x.PlayerId)
                .ToListAsync();

        var players =
            await _db.Players
                .Where(x => !drafted.Contains(x.PlayerId))
                .OrderByDescending(x => x.ProjectedPoints)
                .ToListAsync();

        return Ok(players);
    }

    [HttpGet("recommendation/{franchiseId}")]
    public async Task<IActionResult> GetRecommendation(
        string franchiseId)
    {
        var recommendation =
            await _recommendation
                .GetRecommendationAsync(franchiseId);

        if (recommendation == null)
            return NotFound();

        return Ok(recommendation);
    }

    [HttpGet("picks")]
    public async Task<IActionResult> GetDraftPicks()
    {
        var picks =
            await _db.DraftPicks
                .OrderBy(x => x.PickNumber)
                .ToListAsync();

        return Ok(picks);
    }
}
