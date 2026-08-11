from puzzles import riddle_safe
import random


memory_tiles = [
    (tx, ty)
    for ty in range(4, 11)
    for tx in range(2, 18)
]


def generate_random_path(start_x=2, start_y=7):
    """
    Generate a simple connected path from player position to safe.
    Path goes roughly from left to right with minimal variation.
    Safe is at (17, 7), so we create a path from (2,7) to (17,7).
    """
    import random
    
    # Start from player position
    start = (start_x, start_y)
    path = [start]
    
    current_x, current_y = start_x, start_y
    safe_x = 17
    safe_y = 7
    
    # Create a simple path moving generally towards the safe
    # Path length approximately 15-18 steps
    while current_x < safe_x:
        # Move mostly right, occasionally up/down
        if random.random() < 0.7:
            # 70% of the time, move right
            current_x += 1
        else:
            # 30% of the time, move up or down (stay within bounds)
            dy = random.choice([-1, 1])
            new_y = current_y + dy
            if 4 <= new_y <= 10:
                current_y = new_y
        
        # Keep within bounds
        if current_x > 17:
            current_x = 17
        if current_y < 4:
            current_y = 4
        elif current_y > 10:
            current_y = 10
            
        if (current_x, current_y) not in path:
            path.append((current_x, current_y))
    
    # Ensure we reach the safe area
    while current_y != safe_y and len(path) < 30:
        dy = -1 if current_y > safe_y else 1
        current_y += dy
        if (current_x, current_y) not in path:
            path.append((current_x, current_y))
    
    return path


memory_path = generate_random_path()


ROOM = {
    "bg": "bg_lab",
    "mode": "memory_floor",
    "memory_tiles": memory_tiles,
    "memory_path": memory_path,
    "memory_show_ms": 15000,
    "generate_memory_path": generate_random_path,

    "objects": (
        [{ "type": "wall", "tx": tx, "ty": 3 } for tx in range(2, 18)] +
        [{ "type": "wall", "tx": tx, "ty": 11 } for tx in range(2, 18)] +
        [{ "type": "wall", "tx": 1, "ty": ty } for ty in range(4, 11)] +
        [{ "type": "wall", "tx": 18, "ty": ty } for ty in range(4, 11)] +
        [
        { "type": "safe", "tx": 14, "ty": 7, "size": 2,
          "label": "Towel Safe",
          "on_interact": riddle_safe(
              "As I dry I get wet. What am I?",
              "towel",
              "RICH",
              grants_key="room2_exit_key",
              label="Towel Safe"
          ) },
        ]
    ),

    "doors": [
        {
            "tx":       17,
            "ty":       7,
            "key_id":   "room2_exit_key",
            "leads_to": "room_3",
            "spawn":    (2, 7),
            "label":    "To Final Room",
        },
    ],
}
