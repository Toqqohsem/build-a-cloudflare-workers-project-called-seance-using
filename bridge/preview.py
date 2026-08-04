import matplotlib.pyplot as plt
from board import (
    coord, all_symbols, 
    BOARD_WIDTH, BOARD_HEIGHT, 
    ARC_CENTER_X, ARC_CENTER_Y
)

def render_preview(output_path="board_preview.png"):
    fig, ax = plt.subplots(figsize=(10, 7))
    
    # Draw Board Outline
    board_rect = plt.Rectangle((0, 0), BOARD_WIDTH, BOARD_HEIGHT, fill=False, color='black', linewidth=2)
    ax.add_patch(board_rect)
    
    # Plot Symbols
    symbols = all_symbols()
    for sym in symbols:
        x, y = coord(sym)
        ax.plot(x, y, 'ro', markersize=4)
        ax.text(x, y + 5, sym, fontsize=8, ha='center', color='blue')
    
    # Plot Arc Center (Reference)
    ax.plot(ARC_CENTER_X, ARC_CENTER_Y, 'gx', label='Arc Center')
    
    # Settings
    ax.set_xlim(-20, BOARD_WIDTH + 20)
    ax.set_ylim(-140, BOARD_HEIGHT + 20)
    ax.set_aspect('equal', adjustable='box')
    ax.set_title("Ouija Board Gantry Coordinates Preview (mm)")
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.grid(True, linestyle='--', alpha=0.6)
    
    print(f"Saving preview to {output_path}...")
    plt.savefig(output_path, dpi=150)
    plt.close()

if __name__ == "__main__":
    render_preview()
