using Microsoft.EntityFrameworkCore;
using MyFanatasyLeagueAssistant.Fantasy.Domain;

public interface IPlayerRepository
{
    Task<List<Player>> GetAllAsync();

    Task<Player?> GetByIdAsync(string id);

    Task SaveAsync(Player player);
}

public class PlayerRepository : IPlayerRepository
{
    private readonly FantasyContext _context;

    public PlayerRepository(FantasyContext context)
    {
        _context = context;
    }

    public async Task<List<Player>> GetAllAsync()
    {
        return await _context.Players.ToListAsync();
    }

    public async Task<Player?> GetByIdAsync(string id)
    {
        return await _context.Players.FindAsync(id);
    }

    public async Task SaveAsync(Player player)
    {
        _context.Update(player);

        await _context.SaveChangesAsync();
    }
}