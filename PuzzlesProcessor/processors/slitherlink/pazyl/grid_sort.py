def sort_cells_into_grid(cells):
    # sort by Y (rows first)
    cells_sorted = sorted(cells, key=lambda c: c["centroid"][1])

    rows = []
    current = [cells_sorted[0]]

    for c in cells_sorted[1:]:
        if abs(c["centroid"][1] - current[-1]["centroid"][1]) < 25:
            current.append(c)
        else:
            rows.append(current)
            current = [c]
    rows.append(current)

    # sort rows by Xs
    for r in rows:
        r.sort(key=lambda c: c["centroid"][0])

    return rows
