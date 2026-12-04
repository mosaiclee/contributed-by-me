// Shared vector note heads for the score, note keys, swing preview and score export.
function head(stroke, type) {
  if (stroke === 'B') {
    // Keep both counters to the left of the stem, including on small grace notes.
    return '<path fill="currentColor" fill-rule="evenodd" d="M-9.3-6.6h7.4c3.5 0 5.5 1.4 5.5 3.8 0 1.5-.9 2.5-2.2 3.1 1.6.5 2.5 1.5 2.5 2.9 0 2.4-2.2 4-5.9 4h-9.2zM-6.8-4.1l-.4 3.1h3.7c1.5 0 2.3-.6 2.3-1.7 0-.9-.8-1.4-2.2-1.4zM-7.5 1.3l-.4 3.4h4.1c1.5 0 2.4-.6 2.4-1.8 0-1-.8-1.6-2.3-1.6z"/>';
  }
  if (stroke === 'X' && type === 'shekere') {
    return '<g fill="currentColor">' + [0, 60, 120, 180, 240, 300].map(angle =>
      '<ellipse cx="-3" cy="-5" rx="1.55" ry="2.65" transform="rotate(' + angle + ' -3 0)"/>').join('') + '</g>';
  }
  if (stroke === 'K') {
    return '<path d="M-8 0l5.4-5.3L2.8 0l-5.4 5.3z" fill="none" stroke="currentColor" stroke-width="2.35" stroke-linejoin="round"/>';
  }
  if (stroke === 'H') {
    return '<path d="M-7.4-3.8l8.4 7.6m0-7.6-8.4 7.6" fill="none" stroke="currentColor" stroke-width="2.15" stroke-linecap="round"/>';
  }
  if (stroke === 'P') return '<circle cx="-3" cy="0" r="3" fill="currentColor"/>';
  if (['S', 'G', 'M', 'X'].includes(stroke)) {
    const bar = stroke === 'G' || stroke === 'M' ? 'M-9.5 9.8H2.5' : '';
    return '<path d="M-9.7-5.5 2.7 5.5M2.7-5.5-9.7 5.5' + bar +
      '" fill="none" stroke="currentColor" stroke-width="2.65" stroke-linecap="round"/>';
  }
  return '<ellipse cx="-3.65" cy="0" rx="8.15" ry="5.65" transform="rotate(-26 -3.65 0)" fill="currentColor"/>';
}
