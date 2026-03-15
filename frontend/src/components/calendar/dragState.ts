// Shared drag offset so drop targets can show the slot-top indicator during dragover.
// (dataTransfer.getData is blocked by browsers during dragover for security.)
export let currentDragOffsetMin = 0
export function setDragOffsetMin(min: number) { currentDragOffsetMin = min }
