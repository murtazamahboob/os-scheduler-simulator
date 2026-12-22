"""Deadlock detection over a wait-for graph.

The wait-for graph maps each process to the processes it is waiting
for. A cycle in that graph is a deadlock: every process in the cycle
waits for the next one, so none of them can ever proceed.
"""

from __future__ import annotations

# Fictional cycle: P1 waits for P2, P2 waits for P3, P3 waits for P1.
DEADLOCKED_GRAPH: dict[str, tuple[str, ...]] = {
    "P1": ("P2",),
    "P2": ("P3",),
    "P3": ("P1",),
    "P4": ("P1",),  # blocked behind the cycle, but not part of it
}

# Fictional acyclic graph: a chain that ends at a running process.
SAFE_GRAPH: dict[str, tuple[str, ...]] = {
    "P1": ("P2",),
    "P2": ("P3",),
    "P3": (),
    "P4": ("P3",),
}


def _validate(graph: dict[str, tuple[str, ...] | list[str]]) -> dict[str, list[str]]:
    if not graph:
        raise ValueError("wait-for graph must not be empty")
    cleaned: dict[str, list[str]] = {}
    for pid, waiting_for in graph.items():
        if not isinstance(pid, str) or not pid:
            raise ValueError("every pid must be a non-empty string")
        targets = list(waiting_for)
        for target in targets:
            if not isinstance(target, str) or not target:
                raise ValueError("every wait target must be a non-empty string")
            if target not in graph:
                raise ValueError(f"unknown wait target: {target}")
        cleaned[pid] = targets
    return cleaned


def find_cycle(
    graph: dict[str, tuple[str, ...] | list[str]],
) -> list[str] | None:
    """Return one cycle as ``[a, b, ..., a]``, or None if acyclic.

    Iterative DFS with white/grey/black colouring; nodes are visited
    in sorted order so the reported cycle is deterministic.
    """
    cleaned = _validate(graph)
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {pid: WHITE for pid in cleaned}
    parent: dict[str, str | None] = {pid: None for pid in cleaned}

    for root in sorted(cleaned):
        if colour[root] != WHITE:
            continue
        stack: list[tuple[str, int]] = [(root, 0)]
        colour[root] = GREY
        while stack:
            node, child_index = stack[-1]
            targets = cleaned[node]
            if child_index < len(targets):
                stack[-1] = (node, child_index + 1)
                nxt = targets[child_index]
                if colour[nxt] == GREY:
                    if nxt == node:
                        return [node, node]
                    # Back edge: walk parents from node up to nxt.
                    cycle = [node]
                    cursor = parent[node]
                    while cursor is not None and cursor != nxt:
                        cycle.append(cursor)
                        cursor = parent[cursor]
                    cycle.append(nxt)
                    cycle.reverse()
                    cycle.append(nxt)
                    return cycle
                if colour[nxt] == WHITE:
                    colour[nxt] = GREY
                    parent[nxt] = node
                    stack.append((nxt, 0))
            else:
                colour[node] = BLACK
                stack.pop()
    return None


def has_deadlock(graph: dict[str, tuple[str, ...] | list[str]]) -> bool:
    """True exactly when the wait-for graph contains a cycle."""
    return find_cycle(graph) is not None


def blocked_processes(
    graph: dict[str, tuple[str, ...] | list[str]],
) -> list[str]:
    """Processes that can never proceed: cycle members plus everyone
    waiting (transitively) on a cycle member. Sorted, deterministic.
    """
    cleaned = _validate(graph)
    cycle = find_cycle(cleaned)
    if cycle is None:
        return []
    stuck = set(cycle[:-1])
    changed = True
    while changed:
        changed = False
        for pid, targets in cleaned.items():
            if pid not in stuck and any(t in stuck for t in targets):
                stuck.add(pid)
                changed = True
    return sorted(stuck)
