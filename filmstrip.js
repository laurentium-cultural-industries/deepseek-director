function filmstrip(frames, pins, slots) {
  const target = Math.min(slots, frames.length);
  const chosen = new Set([frames[0], frames[frames.length - 1]]);

  // Snap each pin to its nearest source frame (ascending scan keeps ties earlier);
  // adding an already-selected frame is a no-op, so it is skipped.
  for (const pin of pins) {
    if (chosen.size >= target) break;
    let nearest = frames[0];
    for (const frame of frames) {
      if (Math.abs(frame - pin) < Math.abs(nearest - pin)) nearest = frame;
    }
    chosen.add(nearest);
  }

  // Greedily fill remaining slots with the frame farthest from any selected frame.
  while (chosen.size < target) {
    let best = null;
    let bestDistance = -1;
    for (const frame of frames) {
      if (chosen.has(frame)) continue;
      let nearest = Infinity;
      for (const pick of chosen) {
        const distance = Math.abs(frame - pick);
        if (distance < nearest) nearest = distance;
      }
      if (nearest > bestDistance) {
        best = frame;
        bestDistance = nearest;
      }
    }
    chosen.add(best);
  }

  return Array.from(chosen).sort((a, b) => a - b);
}
