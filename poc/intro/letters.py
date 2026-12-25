"""The KEFRENS letters as trapezoids, and how they fly: measured on the original's
frames (Amiga pixels).  A letter is 212 high at first; (y0, y1, left at y0, left at y1,
right at y0, right at y1), the right side not included.  Letters that overlap invert
each other, so the parts of one letter must not."""
STROKE = None  # ASSET REMOVED: the letters' strokes (Kefrens' Desert Dream; see MISSING.md)
WORD = "KEFRENS"
START = 323                                         # the tune's frame; a letter every 6
HIGH = [212, 186, 161, 133, 107, 82, 71]            # every 2 frames
# its left edge at each of those; the last: where it rests
PATH = None  # ASSET REMOVED: the letters' path (Kefrens' Desert Dream; see MISSING.md)
SHRINK = 375                                        # from here the word shrinks, 1.08 pixels a frame
WIDE = 328
