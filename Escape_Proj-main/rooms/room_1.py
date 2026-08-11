from puzzles import riddle_safe


ROOM = {
    "bg": "bg_hallway",
    "mode": "camera_hall",
    "camera": {
        "tx": 17,
        "ty": 7,
        "sweep_deg": 62,
        "speed_deg": 1.2,
        "cone_deg": 24,
        "reach": 620,
    },

    "objects": (
        [{ "type": "wall", "tx": tx, "ty": 4 } for tx in range(2, 18)] +
        [{ "type": "wall", "tx": tx, "ty": 10 } for tx in range(2, 18)] +
        [
        { "type": "safe", "tx": 14, "ty": 7, "size": 2,
          "label": "Coin Safe",
          "on_interact": riddle_safe(
              "I have 2 faces but one body. What am I?",
              "coin",
              "",
              grants_key="room1_exit_key",
              label="Coin Safe"
          ) },
        ]
    ),

    "doors": [
        {
            "tx":       17,
            "ty":       7,
            "key_id":   "room1_exit_key",
            "leads_to": "room_2",
            "spawn":    (2, 7),
            "label":    "To Room 2",
        },
    ],
}
