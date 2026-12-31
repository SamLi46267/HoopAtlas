export function canUseQuizShortcut(event: KeyboardEvent) {
  const target = event.target instanceof Element ? event.target : null;
  return !event.defaultPrevented && !event.isComposing && !event.repeat &&
    !event.ctrlKey && !event.metaKey && !event.altKey && (!event.shiftKey || /^[a-d]$/i.test(event.key)) &&
    !target?.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"]), [role="dialog"]') &&
    !document.querySelector('[popover]:popover-open');
}
