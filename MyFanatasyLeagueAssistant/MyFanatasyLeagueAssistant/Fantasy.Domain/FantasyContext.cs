using Microsoft.EntityFrameworkCore;
using MyFanatasyLeagueAssistant.Fantasy.Domain;

namespace MyFanatasyLeagueAssistant.Fantasy.Domain; 
public class FantasyContext(DbContextOptions<FantasyContext> options) : DbContext(options)
{

    public DbSet<Player> Players => Set<Player>();

    public DbSet<DraftPick> DraftPicks => Set<DraftPick>();

    public DbSet<Franchise> Franchises => Set<Franchise>();
     public DbSet<WeeklyPlayerScores> WeeklyPlayerScores => Set<WeeklyPlayerScores>();


         protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Player>().HasKey(p => p.PlayerId);
        modelBuilder.Entity<DraftPick>().HasKey(d => d.Id);
        modelBuilder.Entity<Franchise>().HasKey(f => f.FranchiseId);
        modelBuilder.Entity<WeeklyPlayerScores>().HasKey(w => w.PlayerId);

        base.OnModelCreating(modelBuilder);
    }
}