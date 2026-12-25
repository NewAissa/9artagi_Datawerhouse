"""Run all 9ARTAGI Matplotlib dashboards."""
from visualization.player_performance import generate_dashboard as player
from visualization.age_analysis import generate_dashboard as age
from visualization.scouting_analysis import generate_dashboard as scouting
from visualization.data_quality import generate_dashboard as quality

def main():
    print("Generating 9ARTAGI Matplotlib dashboards...")
    player()
    age()
    scouting()
    quality()
    print("Dashboard generation finished. Check reports/matplotlib/.")

if __name__ == "__main__":
    main()
