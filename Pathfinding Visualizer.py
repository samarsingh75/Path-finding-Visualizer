"""
pathmind.py
PathMind AI - Pathfinding Visualizer (Tkinter)
Includes: BFS, DFS, A*, Best-First Search (Greedy)
Controls: Place walls, set Start/Goal, Run algorithms, Reset, Animation speed
Author: Generated for student's AI syllabus project
"""

import tkinter as tk
from tkinter import messagebox
import time
import heapq
from collections import deque

# ---------- CONFIG ----------
ROWS, COLS = 20, 20
CELL_SIZE = 30
PADDING = 2
WINDOW_TITLE = "PathMind AI - Pathfinding Visualizer"
# Colors matching user's preference:
COLOR_EMPTY = "white"     # ⬜
COLOR_WALL = "black"      # ⬛
COLOR_START = "green"     # 🟩
COLOR_GOAL = "red"        # 🟥
COLOR_VISITED = "skyblue" # 🟦
COLOR_PATH = "gold"       # 🟨

# ---------- NODE REPRESENTATION ----------
class Cell:
    def __init__(self, r, c):
        self.r = r
        self.c = c
        self.is_wall = False
        self.is_start = False
        self.is_goal = False

    def pos(self):
        return (self.r, self.c)

# ---------- GRID & GUI ----------
class GridGUI(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.rows = ROWS
        self.cols = COLS
        self.cell_size = CELL_SIZE
        self.mode = "wall"   # modes: wall, start, goal
        self.grid = [[Cell(r, c) for c in range(self.cols)] for r in range(self.rows)]
        self.start = None
        self.goal = None
        self.running = False
        self.visited_count = 0
        self.animation_delay = 30  # ms (will be tied to slider)

        # UI elements
        self.canvas = tk.Canvas(self, width=self.cols*self.cell_size,
                                     height=self.rows*self.cell_size, bg="white")
        self.canvas.pack(side=tk.TOP)
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<B1-Motion>", self.on_left_drag)
        self.canvas.bind("<Button-3>", self.on_right_click)

        # draw initial grid
        self.rects = [[None]*self.cols for _ in range(self.rows)]
        self.draw_grid()

        # Controls
        ctrl = tk.Frame(self)
        ctrl.pack(side=tk.TOP, fill=tk.X, pady=6)

        tk.Button(ctrl, text="Mode: Place Wall", command=self.set_mode_wall).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Set Start", command=self.set_mode_start).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Set Goal", command=self.set_mode_goal).pack(side=tk.LEFT, padx=4)

        tk.Button(ctrl, text="Run BFS", command=lambda:self.run_algo("bfs")).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Run DFS", command=lambda:self.run_algo("dfs")).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Run A*", command=lambda:self.run_algo("astar")).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Run Best-First", command=lambda:self.run_algo("best")).pack(side=tk.LEFT, padx=4)

        tk.Button(ctrl, text="Reset", command=self.reset).pack(side=tk.RIGHT, padx=4)

        # Speed slider + metrics
        bottom = tk.Frame(self)
        bottom.pack(side=tk.TOP, fill=tk.X, pady=6)
        tk.Label(bottom, text="Speed:").pack(side=tk.LEFT)
        self.speed_slider = tk.Scale(bottom, from_=1, to=100, orient=tk.HORIZONTAL, command=self.on_speed_change)
        self.speed_slider.set(50)
        self.speed_slider.pack(side=tk.LEFT, padx=6)

        self.status_label = tk.Label(bottom, text="Nodes Visited: 0    Path Length: 0    Time: 0.000s")
        self.status_label.pack(side=tk.LEFT, padx=12)

    def draw_grid(self):
        for r in range(self.rows):
            for c in range(self.cols):
                x1 = c*self.cell_size + PADDING
                y1 = r*self.cell_size + PADDING
                x2 = x1 + self.cell_size - 2*PADDING
                y2 = y1 + self.cell_size - 2*PADDING
                rect = self.canvas.create_rectangle(x1,y1,x2,y2, fill=COLOR_EMPTY, outline="lightgray")
                self.rects[r][c] = rect

    def coord_to_cell(self, x, y):
        c = x // self.cell_size
        r = y // self.cell_size
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return r, c
        return None

    def on_left_click(self, event):
        if self.running: return
        pos = self.coord_to_cell(event.x, event.y)
        if not pos: return
        r,c = pos
        if self.mode == "wall":
            self.toggle_wall(r,c)
        elif self.mode == "start":
            self.set_start_cell(r,c)
        elif self.mode == "goal":
            self.set_goal_cell(r,c)

    def on_left_drag(self, event):
        if self.running: return
        pos = self.coord_to_cell(event.x, event.y)
        if not pos: return
        r,c = pos
        if self.mode == "wall":
            self.set_wall(r,c, True)

    def on_right_click(self, event):
        # right click removes wall / start / goal
        if self.running: return
        pos = self.coord_to_cell(event.x, event.y)
        if not pos: return
        r,c = pos
        cell = self.grid[r][c]
        if cell.is_start:
            cell.is_start = False
            self.start = None
        if cell.is_goal:
            cell.is_goal = False
            self.goal = None
        if cell.is_wall:
            cell.is_wall = False
        self.color_cell(r,c, COLOR_EMPTY)

    def set_mode_wall(self): self.mode = "wall"
    def set_mode_start(self): self.mode = "start"
    def set_mode_goal(self): self.mode = "goal"

    def set_wall(self, r, c, state=True):
        cell = self.grid[r][c]
        if cell.is_start or cell.is_goal: return
        cell.is_wall = state
        self.color_cell(r,c, COLOR_WALL if state else COLOR_EMPTY)

    def toggle_wall(self, r, c):
        self.set_wall(r,c, not self.grid[r][c].is_wall)

    def set_start_cell(self, r, c):
        cell = self.grid[r][c]
        if cell.is_wall or cell.is_goal: return
        # clear previous
        if self.start:
            pr, pc = self.start
            self.grid[pr][pc].is_start = False
            self.color_cell(pr,pc, COLOR_EMPTY)
        cell.is_start = True
        self.start = (r,c)
        self.color_cell(r,c, COLOR_START)

    def set_goal_cell(self, r, c):
        cell = self.grid[r][c]
        if cell.is_wall or cell.is_start: return
        if self.goal:
            pr, pc = self.goal
            self.grid[pr][pc].is_goal = False
            self.color_cell(pr,pc, COLOR_EMPTY)
        cell.is_goal = True
        self.goal = (r,c)
        self.color_cell(r,c, COLOR_GOAL)

    def color_cell(self, r, c, color):
        rect = self.rects[r][c]
        self.canvas.itemconfig(rect, fill=color)

    def reset_visuals(self):
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid[r][c]
                if cell.is_start:
                    self.color_cell(r,c, COLOR_START)
                elif cell.is_goal:
                    self.color_cell(r,c, COLOR_GOAL)
                elif cell.is_wall:
                    self.color_cell(r,c, COLOR_WALL)
                else:
                    self.color_cell(r,c, COLOR_EMPTY)
        self.status_label.config(text="Nodes Visited: 0    Path Length: 0    Time: 0.000s")
        self.visited_count = 0

    def reset(self):
        if self.running:
            messagebox.showinfo("Wait", "Algorithm is running. Please wait.")
            return
        # reset everything
        self.grid = [[Cell(r, c) for c in range(self.cols)] for r in range(self.rows)]
        self.start = None
        self.goal = None
        for r in range(self.rows):
            for c in range(self.cols):
                self.color_cell(r,c, COLOR_EMPTY)

    # ---------- helpers ----------
    def neighbors(self, node):
        r, c = node
        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        res = []
        for dr,dc in dirs:
            nr, nc = r+dr, c+dc
            if 0<=nr<self.rows and 0<=nc<self.cols and not self.grid[nr][nc].is_wall:
                res.append((nr,nc))
        return res

    def reconstruct_path(self, came_from, end):
        path = []
        cur = end
        while cur in came_from:
            path.append(cur)
            cur = came_from[cur]
        path.reverse()
        for (r,c) in path:
            if (r,c) != self.start and (r,c) != self.goal:
                self.color_cell(r,c, COLOR_PATH)
        return len(path)

    # ---------- animation & metrics ----------
    def mark_visited(self, node):
        r,c = node
        if node != self.start and node != self.goal:
            self.color_cell(r,c, COLOR_VISITED)
        self.visited_count += 1
        # update metrics quickly
        self.status_label.config(text=f"Nodes Visited: {self.visited_count}    Path Length: -    Time: -")

    def update_metrics_final(self, nodes_visited, path_len, elapsed):
        self.status_label.config(text=f"Nodes Visited: {nodes_visited}    Path Length: {path_len}    Time: {elapsed:.3f}s")

    # ---------- algorithm runners (with animation scheduling) ----------
    def run_algo(self, name):
        if self.running:
            messagebox.showinfo("Wait", "Algorithm already running")
            return
        if not self.start or not self.goal:
            messagebox.showwarning("Missing", "Please set both Start and Goal nodes.")
            return
        self.running = True
        self.visited_count = 0
        self.reset_visuals()
        # choose algorithm generator
        if name == "bfs":
            gen = self._bfs()
        elif name == "dfs":
            gen = self._dfs()
        elif name == "astar":
            gen = self._astar()
        elif name == "best":
            gen = self._best_first()
        else:
            self.running = False
            return
        start_time = time.time()
        # animate generator
        def step():
            try:
                status = next(gen)
                # status is ('visit', node) or ('path', came_from, end) or ('done', info)
                if status[0] == 'visit':
                    self.mark_visited(status[1])
                    self.after(self.animation_delay, step)
                elif status[0] == 'path':
                    came_from, end = status[1], status[2]
                    path_len = self.reconstruct_path(came_from, end)
                    elapsed = time.time() - start_time
                    self.update_metrics_final(self.visited_count, path_len, elapsed)
                    self.running = False
                elif status[0] == 'no_path':
                    elapsed = time.time() - start_time
                    self.update_metrics_final(self.visited_count, 0, elapsed)
                    messagebox.showinfo("Result", "No path found")
                    self.running = False
                else:
                    self.running = False
            except StopIteration:
                self.running = False
        step()

    # ---------- ALGORITHMS IMPLEMENTED AS GENERATORS ----------
    def _bfs(self):
        start = self.start
        goal = self.goal
        q = deque()
        q.append(start)
        visited = set([start])
        came_from = {}
        while q:
            node = q.popleft()
            if node == goal:
                yield ('path', came_from, node)
                return
            for nb in self.neighbors(node):
                if nb not in visited:
                    visited.add(nb)
                    came_from[nb] = node
                    q.append(nb)
                    yield ('visit', nb)
        yield ('no_path',)

    def _dfs(self):
        start = self.start
        goal = self.goal
        stack = [start]
        visited = set([start])
        came_from = {}
        while stack:
            node = stack.pop()
            if node == goal:
                yield ('path', came_from, node)
                return
            for nb in self.neighbors(node):
                if nb not in visited:
                    visited.add(nb)
                    came_from[nb] = node
                    stack.append(nb)
                    yield ('visit', nb)
        yield ('no_path',)

    def _astar(self):
        # A*: f = g + h (Manhattan)
        start = self.start
        goal = self.goal
        def h(a,b):
            return abs(a[0]-b[0]) + abs(a[1]-b[1])
        open_heap = []
        heapq.heappush(open_heap, (h(start,goal), 0, start))  # (f, g, node)
        came_from = {}
        gscore = {start: 0}
        closed = set()
        while open_heap:
            f, g, node = heapq.heappop(open_heap)
            if node in closed:
                continue
            closed.add(node)
            if node == goal:
                yield ('path', came_from, node)
                return
            for nb in self.neighbors(node):
                tentative_g = g + 1
                if tentative_g < gscore.get(nb, float('inf')):
                    gscore[nb] = tentative_g
                    came_from[nb] = node
                    heapq.heappush(open_heap, (tentative_g + h(nb,goal), tentative_g, nb))
                    yield ('visit', nb)
        yield ('no_path',)

    def _best_first(self):
        # Greedy Best-First Search: prioritize by heuristic only
        start = self.start
        goal = self.goal
        def h(a,b):
            return abs(a[0]-b[0]) + abs(a[1]-b[1])
        open_heap = []
        heapq.heappush(open_heap, (h(start,goal), start))
        came_from = {}
        visited = set([start])
        while open_heap:
            _, node = heapq.heappop(open_heap)
            if node == goal:
                yield ('path', came_from, node)
                return
            for nb in self.neighbors(node):
                if nb not in visited:
                    visited.add(nb)
                    came_from[nb] = node
                    heapq.heappush(open_heap, (h(nb,goal), nb))
                    yield ('visit', nb)
        yield ('no_path',)

    def on_speed_change(self, val):
        # Slider 1..100 -> map to delay 200..5 ms (fast at high values)
        v = int(val)
        self.animation_delay = max(3, int(300 - (v*2.5)))  # tuned mapping

# ---------- MAIN ----------
def main():
    root = tk.Tk()
    root.title(WINDOW_TITLE)
    gui = GridGUI(root)
    gui.pack()
    # helpful instructions
    info = ("Left-click to place walls (or hold & drag).\n"
            "Right-click to remove wall/start/goal.\n"
            "Use 'Set Start' / 'Set Goal' then click a cell to place.\n"
            "Choose an algorithm and press Run.\n")
    tk.Label(root, text=info, justify=tk.LEFT).pack(side=tk.TOP, pady=6)
    root.mainloop()

if __name__ == "__main__":
    main()
