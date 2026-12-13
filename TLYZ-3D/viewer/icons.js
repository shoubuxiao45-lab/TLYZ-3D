const glyphs={
  home:'M3 11 12 3l9 8v10h-6v-7H9v7H3Z',
  plus:'M12 5v14M5 12h14',minus:'M5 12h14',
  expand:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',
  layers:'M12 3 2 8l10 5 10-5ZM2 12l10 5 10-5M2 16l10 5 10-5',
  down:'M5 9l7 7 7-7',up:'M5 15l7-7 7 7',cross:'M5 5l14 14M19 5 5 19',
  target:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 1v6m11 5h-6m-5 11v-6M1 12h6',
  pin:'M12 22S4 15 4 10a8 8 0 0 1 16 0c0 5-8 12-8 12ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  orbit:'M8 8V6l4-2 4 2v6l-4 2-4-2v-2M5 8c-2 1-3 2-3 4 0 4 6 6 11 6 4 0 9-3 9-6 0-1-1-3-3-4m-8 8 3 2-3 3',
  cube:'M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10',
  walk:'M16 4a2 2 0 1 1-4 0 2 2 0 1 1 4 0M5 13l1-4 5-2 4 5 4 1M12 8l-2 6-2 5-4 2m7-8 4 3 2 6',
  sky:'M2 17 7 6l5 3 5-3 5 11-6 3-4-2-4 2ZM12 9v9m5-12-1 14M7 6l1 14',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4.5 2.6c-1.3.7-1.5 1.1-1.5 2.4m0 3v.1',
  external:'M13 4h7v7M20 4 9 15M9 5H4v15h15v-5'
};
export function icon(id) {
  return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.75" aria-hidden="true"><path d="'+glyphs[id]+'"/></svg>';
}
for (const el of document.querySelectorAll('[data-icon]'))el.innerHTML=icon(el.dataset.icon);
