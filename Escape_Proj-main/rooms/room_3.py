from puzzles import final_escape_puzzle


ROOM = {
    "bg": "bg_lab",
    "mode": "final_exit",

    "objects": (
        [{ "type": "wall", "tx": tx, "ty": 4 } for tx in range(2, 18)] +
        [{ "type": "wall", "tx": tx, "ty": 10 } for tx in range(2, 18)] +
        [
        { "type": "safe", "tx": 14, "ty": 7, "size": 2,
          "label": "Exit Door",
          "solid": False,
          "on_interact": final_escape_puzzle("RICH", "Exit Door") },
        ]
    ),

    "doors": [],
}
