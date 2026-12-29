import random

from flask import Flask, jsonify, render_template_string, request, session

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

WINS = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6),
        (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def new_game(vs_cpu=False, score=None):
    return {
        "board": [""] * 9,
        "turn": "X",
        "over": False,
        "line": [],
        "message": "X's turn",
        "vs_cpu": vs_cpu,
        "score": score or {"X": 0, "O": 0, "D": 0},
    }


def play(game, i):
    board, turn = game["board"], game["turn"]
    board[i] = turn

    for line in WINS:
        if all(board[n] == turn for n in line):
            game.update(over=True, line=list(line), message=f"{turn} wins!")
            game["score"][turn] += 1
            return

    if all(board):
        game.update(over=True, message="It's a draw")
        game["score"]["D"] += 1
        return

    game["turn"] = "O" if turn == "X" else "X"
    game["message"] = f"{game['turn']}'s turn"


def cpu_move(board):
    """Win if possible, else block, else take the center, else pick randomly."""
    empty = [i for i, value in enumerate(board) if not value]
    for player in ("O", "X"):
        for i in empty:
            if any(i in line and all(n == i or board[n] == player for n in line)
                   for line in WINS):
                return i
    return 4 if 4 in empty else random.choice(empty)


PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>XOXO Game</title>
<style>
  body { margin:0; padding:20px; background:#21453a; color:#f4f6ee;
         font-family:"Comic Sans MS",cursive; text-align:center; }
  main { max-width:360px; margin:auto; }
  #board { display:grid; grid-template-columns:repeat(3,1fr); gap:6px; background:#a9c4b8; }
  .cell { aspect-ratio:1; border:0; background:#21453a; color:#f4f6ee;
          font-family:inherit; font-size:3.5rem; cursor:pointer; }
  .X { color:#ffd45c; } .O { color:#ff9eb0; } .win { background:#356a5a; }
  .controls button { margin:18px 5px; padding:10px 16px; font-family:inherit; cursor:pointer; }
</style>
</head>
<body>
<main>
  <h1>XOXO</h1>
  <p id="score"></p>
  <h3 id="status"></h3>
  <div id="board"></div>
  <div class="controls">
    <button onclick="send('/new')">New round</button>
    <button id="mode" onclick="send('/mode')"></button>
  </div>
</main>
<script>
const boardEl = document.getElementById('board');
const cells = [...Array(9)].map((_, i) => {
  const b = document.createElement('button');
  b.onclick = () => send('/move', { cell: i });
  boardEl.appendChild(b);
  return b;
});

async function send(url, data = {}) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  const g = await res.json();
  cells.forEach((c, i) => {
    c.textContent = g.board[i];
    c.className = 'cell ' + g.board[i] + (g.line.includes(i) ? ' win' : '');
    c.setAttribute('aria-label', 'Square ' + (i + 1) + ' ' + g.board[i]);
  });
  document.getElementById('status').textContent = g.message;
  document.getElementById('score').textContent =
    `X: ${g.score.X} | Draws: ${g.score.D} | O: ${g.score.O}`;
  document.getElementById('mode').textContent =
    g.vs_cpu ? 'Play with a friend' : 'Play vs computer';
}

send('/state');
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.post("/state")
def state():
    session.setdefault("game", new_game())
    return jsonify(session["game"])


@app.post("/move")
def move():
    game = session.get("game") or new_game()
    i = (request.get_json(silent=True) or {}).get("cell")

    if isinstance(i, int) and 0 <= i < 9 and not game["over"] and not game["board"][i]:
        play(game, i)
        if game["vs_cpu"] and not game["over"]:
            play(game, cpu_move(game["board"]))

    session["game"] = game
    return jsonify(game)


@app.post("/new")
def new_round():
    old = session.get("game") or new_game()
    session["game"] = new_game(old["vs_cpu"], old["score"])
    return jsonify(session["game"])


@app.post("/mode")
def change_mode():
    old = session.get("game") or new_game()
    session["game"] = new_game(not old["vs_cpu"])
    return jsonify(session["game"])


if __name__ == "__main__":
    app.run(debug=True)
