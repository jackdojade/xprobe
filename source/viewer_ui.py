#!/usr/bin/env python3
"""Project-agnostic HTML, CSS, and JS templates for the Schematic <-> PCB Cross-Probe Viewer.

Provides both:
- Embeddable Tab 07 fragments (`CROSSPROBE_CSS`, `CROSSPROBE_NAV_BTN`, `CROSSPROBE_PANEL_HTML`, `CROSSPROBE_JS`)
- Full-screen standalone HTML template (`STANDALONE_VIEWER_TEMPLATE`) with no header/navigation chrome.
"""

from __future__ import annotations

CROSSPROBE_CSS = r"""
/* ── SCHEMATIC <-> PCB CROSS-PROBE VIEWER ────────────────────────────── */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}
.cp-workspace,
.cp-workspace * {
  box-sizing: border-box;
}
.cp-workspace button,
.cp-workspace input,
.cp-workspace select,
.cp-workspace textarea {
  font-family: inherit;
}
body.cp-fullwidth {
  overflow: hidden;
}
body.cp-fullwidth main.wrap {
  max-width: none;
  width: 100%;
  padding: 0;
  margin: 0;
}
body.cp-fullwidth #panel-cross-probe {
  padding: 0;
  margin: 0;
}

.cp-workspace {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: calc(100vh - var(--cp-masthead-h, 0px));
  height: calc(100dvh - var(--cp-masthead-h, 0px));
  gap: 0;
  margin: 0;
  padding: 0;
}
.cp-split {
  display: flex;
  width: 100%;
  height: 100%;
  min-height: 0;
  border: none;
  border-radius: 0;
  overflow: hidden;
  background: var(--surface);
  box-shadow: none;
}
.cp-pane {
  display: flex;
  flex-direction: column;
  min-width: 320px;
  height: 100%;
  overflow: hidden;
}
.cp-pane-left {
  flex: 0 0 50%;
  background: var(--surface);
  transition: flex-basis 0.28s cubic-bezier(0.2, 0, 0, 1);
}
.cp-pane-left.resizing,
.cp-split[data-split-dir="horizontal"] .cp-pane-left,
.cp-split:not([data-view-mode="split"]) .cp-pane-left {
  transition: none !important;
}
.cp-pane-right {
  flex: 1 1 50%;
  background: #1B1D20;
  color: #E6EDF3;
}
.cp-view {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}
.cp-view:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: -2px;
}
.cp-view:focus-visible::after {
  content: '';
  position: absolute;
  inset: 0;
  border: 2px solid var(--primary);
  pointer-events: none;
  z-index: 50;
}
.cp-view-sch {
  background: var(--surface);
  color: var(--ink);
}
.cp-view-pcb,
.cp-view-3d,
.cp-view-ar {
  background: #1B1D20;
  color: #E6EDF3;
}
.cp-view-pool {
  display: none !important;
}
.cp-splitter {
  flex: 0 0 5px;
  background: var(--surface-variant);
  border-left: 1px solid var(--line);
  border-right: 1px solid var(--line);
  cursor: col-resize;
  position: relative;
  z-index: 6;
  touch-action: none;
  transition: background 0.15s;
}
.cp-splitter:hover,
.cp-splitter.dragging,
.cp-splitter:focus-within {
  background: var(--primary);
  z-index: 30;
}
.cp-splitter:focus-visible {
  background: var(--primary);
  outline: 2px solid var(--gem-ring, var(--primary));
  outline-offset: 1px;
  z-index: 30;
}
.cp-splitter-controls {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border-radius: 6px;
  background: var(--surface-elevated, #282A2C);
  border: 1px solid var(--line-strong, #5F6368);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
  opacity: 0;
  pointer-events: none;
  z-index: 35;
  transition: opacity 0.14s ease;
}
.cp-splitter:hover > .cp-splitter-controls,
.cp-splitter:focus-visible > .cp-splitter-controls,
.cp-splitter:focus-within > .cp-splitter-controls,
.cp-sb-resizer:hover > .cp-splitter-controls,
.cp-sb-resizer:focus-visible > .cp-splitter-controls,
.cp-sb-resizer:focus-within > .cp-splitter-controls {
  opacity: 1;
  pointer-events: auto;
}
.cp-splitter.dragging > .cp-splitter-controls,
.cp-sb-resizer.dragging > .cp-splitter-controls {
  opacity: 0;
  pointer-events: none;
}
.cp-splitter-step-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  min-width: 24px;
  min-height: 24px;
  padding: 0;
  margin: 0;
  border: 1px solid var(--line, #3C4043);
  border-radius: 4px;
  background: var(--surface, #1E1F20);
  color: var(--ink, #E3E3E3);
  font-size: 15px;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  touch-action: manipulation;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.cp-splitter-step-btn:hover:not(:disabled) {
  background: var(--primary);
  color: var(--primary-ink, #062E6F);
  border-color: var(--primary);
}
.cp-splitter-step-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.cp-splitter-step-btn:focus-visible {
  outline: 2px solid var(--gem-ring, var(--primary));
  outline-offset: 1px;
  background: var(--primary);
  color: var(--primary-ink, #062E6F);
  border-color: var(--primary);
}
.cp-pane-head {
  position: relative;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px;
  padding: 5px 10px;
  border-bottom: 1px solid var(--line);
  background: var(--surface-variant);
  font-size: 12px;
  flex-shrink: 0;
}
.cp-view-pcb .cp-pane-head,
.cp-view-3d .cp-pane-head,
.cp-view-ar .cp-pane-head {
  background: #2B2D30;
  border-bottom: 1px solid #3C3F44;
  color: #ECEFF4;
}
.cp-pane-title {
  font-family: var(--font-label);
  font-weight: 600;
  font-size: 12px;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  display: flex;
  align-items: center;
  gap: 6px;
}
.cp-controls {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.cp-layer-swatch {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.35);
  flex-shrink: 0;
}
.cp-layer-badge {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  color: #CBD5E1;
  text-transform: none;
  letter-spacing: 0;
}
.cp-layer-badge.cp-layer-sm {
  font-size: 9.5px;
}
.cp-mini-btn {
  padding: 3px 8px;
  border-radius: var(--radius-button);
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1.2;
}
.cp-mini-btn.cp-icon-btn {
  width: 26px;
  height: var(--ui-toolbar-btn-height, 24px);
  padding: 0;
}
.cp-mini-btn.cp-icon-btn svg {
  width: 16px;
  height: 16px;
  display: block;
  flex-shrink: 0;
}
.cp-mini-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
  pointer-events: none;
}
.cp-mini-btn:hover {
  background: var(--surface-elevated);
}
.cp-view-pcb .cp-mini-btn,
.cp-view-3d .cp-mini-btn,
.cp-view-ar .cp-mini-btn {
  background: #35383D;
  color: #ECEFF4;
  border-color: #4B4F56;
}
.cp-view-pcb .cp-mini-btn:hover,
.cp-view-3d .cp-mini-btn:hover,
.cp-view-ar .cp-mini-btn:hover {
  background: #43474E;
}
.cp-mini-btn.active {
  background: var(--primary);
  color: var(--primary-ink);
  border-color: var(--primary);
}
.cp-view-pcb .cp-mini-btn.active,
.cp-view-3d .cp-mini-btn.active,
.cp-view-ar .cp-mini-btn.active {
  background: #2E75D3;
  color: #FFFFFF;
  border-color: #3B82F6;
}
.cp-page-badge {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--muted);
  white-space: nowrap;
}
.cp-seg-group {
  display: inline-flex;
  align-items: center;
  border-radius: var(--radius-button);
  overflow: hidden;
  border: 1px solid var(--line-strong);
}
.cp-seg-group .cp-mini-btn {
  border: none;
  border-radius: 0;
  border-right: 1px solid var(--line-strong);
  padding: 3px 7px;
}
.cp-seg-group .cp-mini-btn:last-child {
  border-right: none;
}
.cp-view-3d .cp-seg-group {
  border-color: #4B4F56;
}
.cp-view-3d .cp-seg-group .cp-mini-btn {
  border-right-color: #4B4F56;
}
/* ── PANE MODE DROPDOWN ──────────────────────────────────────────────── */
.cp-pane-mode-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
}
.cp-split:not([data-view-mode="split"]) .cp-pane-mode-wrap {
  display: none;
}
.cp-pane-mode-btn {
  gap: 4px;
  padding: 3px 5px 3px 7px;
  height: var(--ui-toolbar-btn-height, 24px);
}
.cp-pane-mode-short {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
}
.cp-pane-mode-ico {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}
.cp-pane-mode-ico svg {
  width: 15px;
  height: 15px;
  display: block;
}
.cp-pane-mode-caret {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  margin-left: -2px;
  flex-shrink: 0;
  opacity: 0.78;
  transition: transform 0.14s ease, opacity 0.14s ease;
}
.cp-pane-mode-caret svg {
  width: 14px;
  height: 14px;
  display: block;
}
.cp-pane-mode-btn[aria-expanded="true"] .cp-pane-mode-caret {
  transform: rotate(180deg);
  opacity: 1;
}
.cp-pane-mode-popup {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  min-width: 168px;
  padding: 5px;
  border-radius: 12px;
  background: var(--gem-surface, #1E1F20);
  color: var(--gem-ink, #E3E3E3);
  border: 1px solid var(--gem-border, #3C4043);
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.36);
  display: flex;
  flex-direction: column;
  gap: 2px;
  z-index: 60;
  transform-origin: top left;
  opacity: 0;
  transform: translateY(-4px) scale(0.96);
  visibility: hidden;
  pointer-events: none;
  transition: opacity 0.14s ease, transform 0.16s ease, visibility 0s linear 0.16s;
}
.cp-pane-mode-popup.open {
  opacity: 1;
  transform: translateY(0) scale(1);
  visibility: visible;
  pointer-events: auto;
  transition: opacity 0.14s ease, transform 0.16s ease, visibility 0s linear 0s;
}
.cp-pane-mode-opt {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 10px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: inherit;
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 400;
  line-height: 1.25;
  text-align: left;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.12s ease, color 0.12s ease;
}
.cp-pane-mode-opt:hover,
.cp-pane-mode-opt:focus-visible {
  background: var(--gem-hover, rgba(255, 255, 255, 0.08));
}
.cp-pane-mode-opt.selected {
  font-weight: 600;
}
.cp-pane-mode-opt:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.cp-pane-mode-opt:disabled:hover {
  background: transparent;
}
.cp-pane-mode-check {
  width: 16px;
  height: 16px;
  flex: 0 0 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--gem-ring, #A8C7FA);
  opacity: 0;
}
.cp-pane-mode-check svg {
  width: 16px;
  height: 16px;
}
.cp-pane-mode-opt.selected .cp-pane-mode-check {
  opacity: 1;
}
.cp-dummy-viewport {
  background: transparent;
}

.cp-pane-body {
  display: flex;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
}
.cp-viewport {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  user-select: none;
  touch-action: none;
}
.cp-viewport canvas {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
}
.cp-3d-viewport,
#cp-3d-canvas {
  touch-action: none;
  overscroll-behavior: none;
}
#cp-3d-ruler-canvas {
  pointer-events: none;
  z-index: 4;
}
.cp-3d-viewcube-wrap {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 118px;
  height: 118px;
  z-index: 6;
  user-select: none;
  touch-action: none;
  --vc-home-bg: rgba(34, 37, 42, 0.84);
  --vc-home-fg: #CBD5E1;
  --vc-home-border: rgba(148, 163, 184, 0.28);
  --vc-home-hover-bg: rgba(59, 130, 246, 0.26);
  --vc-home-hover-fg: #FFFFFF;
  --vc-ring-bg: rgba(255, 255, 255, 0.08);
  --vc-ring-stroke: rgba(148, 163, 184, 0.28);
  --vc-ring-txt: var(--ink-muted);
  --vc-wire: rgba(226, 232, 240, 0.56);
  --vc-txt: #F1F5F9;
  --vc-hover-fill: #3B82F6;
  --vc-active-fill: #2563EB;
  --vc-tip-bg: rgba(17, 24, 39, 0.92);
  --vc-tip-fg: #F8FAFC;
  --vc-tip-border: rgba(148, 163, 184, 0.28);
}
.cp-3d-viewcube-svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  cursor: grab;
  filter: drop-shadow(0 3px 10px rgba(0, 0, 0, 0.35));
}
.cp-3d-viewcube-svg.dragging {
  cursor: grabbing;
}
.cp-vc-home,
.cp-vc-iso {
  position: absolute;
  top: 0;
  width: 24px;
  height: 24px;
  min-width: 24px;
  min-height: 24px;
  padding: 0;
  box-sizing: border-box;
  border-radius: 6px;
  border: 1px solid var(--vc-home-border);
  background: var(--vc-home-bg);
  color: var(--vc-home-fg);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 2;
  backdrop-filter: blur(4px);
  transition: background 0.14s ease, color 0.14s ease, border-color 0.14s ease, transform 0.12s ease;
}
.cp-vc-home {
  left: 0;
}
.cp-vc-iso {
  right: 0;
}
.cp-vc-home svg,
.cp-vc-iso svg {
  width: 14px;
  height: 14px;
  display: block;
}
.cp-vc-home:hover,
.cp-vc-home:focus-visible,
.cp-vc-iso:hover,
.cp-vc-iso:focus-visible {
  background: var(--vc-home-hover-bg);
  color: var(--vc-home-hover-fg);
  border-color: var(--vc-hover-fill);
}
.cp-vc-iso.active {
  background: var(--vc-active-fill);
  color: #FFFFFF;
  border-color: var(--vc-hover-fill);
}
.cp-vc-iso.active:hover,
.cp-vc-iso.active:focus-visible {
  background: var(--vc-hover-fill);
  color: #FFFFFF;
}
.cp-vc-home:active,
.cp-vc-iso:active {
  transform: scale(0.94);
}
.cp-vc-compass-ring {
  fill: var(--vc-ring-bg);
  stroke: var(--vc-ring-stroke);
  stroke-width: 0.9;
  pointer-events: none;
}
.cp-vc-compass-lbl {
  font-family: var(--font-sans, sans-serif);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.04em;
  fill: var(--vc-ring-txt);
  pointer-events: none;
}
.cp-vc-btn {
  cursor: pointer;
}
.cp-vc-poly {
  stroke: none;
  transition: fill 0.12s ease, opacity 0.12s ease;
}
.cp-vc-btn.active .cp-vc-poly {
  fill: var(--vc-active-fill);
  fill-opacity: 0.85;
}
.cp-vc-btn:hover .cp-vc-poly,
.cp-vc-btn:focus-visible .cp-vc-poly {
  fill: var(--vc-hover-fill);
  fill-opacity: 0.96;
}
.cp-vc-wire {
  fill: none;
  stroke: var(--vc-wire);
  stroke-width: 0.85;
  stroke-dasharray: 2.2 1.6;
  stroke-linecap: round;
  stroke-linejoin: round;
  pointer-events: none;
}
.cp-vc-txt {
  font-family: var(--font-sans, sans-serif);
  font-weight: 700;
  letter-spacing: 0.04em;
  fill: var(--vc-txt);
  pointer-events: none;
}
.cp-vc-label {
  position: absolute;
  left: 50%;
  bottom: -16px;
  transform: translateX(-50%);
  padding: 2px 7px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
  line-height: 1.3;
  white-space: nowrap;
  background: var(--vc-tip-bg);
  color: var(--vc-tip-fg);
  border: 1px solid var(--vc-tip-border);
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.12s ease;
}
.cp-vc-label.visible {
  opacity: 1;
}
.cp-vp-watermark {
  position: absolute;
  left: 12px;
  bottom: 10px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  opacity: 0.25;
  pointer-events: none;
  user-select: none;
  z-index: 4;
}
.cp-vp-watermark svg {
  width: 22px;
  height: 22px;
  display: block;
  flex-shrink: 0;
}
.cp-vp-watermark .xprobe-wordmark {
  font-size: 18px;
  line-height: 1;
  color: var(--gem-ink, #E3E3E3);
}

/* ── KICAD SIDEBARS (SCH LEFT / PCB RIGHT) ──────────────────────────── */
.cp-kc-sidebar {
  width: 256px;
  min-width: 0;
  flex: 0 0 256px;
  display: flex;
  flex-direction: column;
  background: #2B2B2B;
  color: #E5E7EB;
  font-family: var(--font-sans);
  font-size: 12px;
  overflow: hidden;
  opacity: 1;
  transition:
    width 0.28s cubic-bezier(0.2, 0, 0, 1),
    flex-basis 0.28s cubic-bezier(0.2, 0, 0, 1),
    opacity 0.2s ease,
    border-color 0.2s ease;
}
.cp-kc-sidebar.resizing {
  transition: none !important;
}
.cp-sb-resizer {
  flex: 0 0 5px;
  width: 5px;
  background: transparent;
  cursor: col-resize;
  position: relative;
  z-index: 5;
  touch-action: none;
  transition: background 0.14s;
}
.cp-sb-resizer:hover,
.cp-sb-resizer.dragging,
.cp-sb-resizer:focus-within {
  background: var(--primary);
  z-index: 30;
}
.cp-sb-resizer:focus-visible {
  background: var(--primary);
  outline: 2px solid var(--gem-ring, var(--primary));
  outline-offset: 1px;
  z-index: 30;
}
.cp-sb-resizer[hidden] {
  display: none !important;
}
/* Workspace-side dynamic collapsible panels:
 * Always dock on the LEFT in #cp-pane-left (and single-pane mode),
 * and always dock on the RIGHT in #cp-pane-right, regardless of which
 * viewer (SCH, PCB, 3D, AR) is currently mounted in the workspace. */
.cp-pane-left .cp-pane-body > .cp-kc-sidebar {
  order: 0;
  border-right: 1px solid #3D3D3D;
  border-left: none;
}
.cp-pane-left .cp-pane-body > .cp-sb-resizer {
  order: 1;
}
.cp-pane-left .cp-pane-body > .cp-viewport {
  order: 2;
}
.cp-pane-right .cp-pane-body > .cp-viewport {
  order: 0;
}
.cp-pane-right .cp-pane-body > .cp-sb-resizer {
  order: 1;
}
.cp-pane-right .cp-pane-body > .cp-kc-sidebar {
  order: 2;
  border-left: 1px solid #3D3D3D;
  border-right: none;
}
.cp-kc-sidebar.collapsed {
  width: 0 !important;
  flex-basis: 0 !important;
  min-width: 0 !important;
  border-left-width: 0 !important;
  border-right-width: 0 !important;
  opacity: 0;
  pointer-events: none;
}
.cp-kc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  background: #232323;
  border-bottom: 1px solid #3B3B3B;
  font-weight: 600;
  font-size: 12px;
  color: #F3F4F6;
  flex-shrink: 0;
}
.cp-kc-close {
  width: 24px;
  height: 24px;
  min-width: 24px;
  min-height: 24px;
  padding: 0;
  border-radius: 50%;
  border: none;
  background: #4B4E52;
  color: #E5E7EB;
  font-size: 13px;
  line-height: 1;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.cp-kc-close:hover {
  background: #6B7280;
}
.cp-kc-close:focus-visible {
  outline: 2px solid var(--gem-ring);
  outline-offset: 2px;
}
.cp-kc-tabs {
  display: flex;
  height: var(--ui-btn-height, 36px);
  box-sizing: border-box;
  align-items: stretch;
  gap: 4px;
  margin: 6px 8px;
  padding: 3px;
  background: var(--gem-surface);
  border: 1px solid var(--gem-border);
  border-radius: 10px;
  flex-shrink: 0;
  min-width: 0;
  max-width: calc(100% - 16px);
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior-x: contain;
  scroll-padding-inline: 6px;
  scrollbar-width: none;
}
.cp-kc-tabs::-webkit-scrollbar {
  display: none;
}
.cp-kc-tabs.is-scroll-right {
  -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 22px), transparent 100%);
  mask-image: linear-gradient(to right, #000 calc(100% - 22px), transparent 100%);
}
.cp-kc-tabs.is-scroll-left {
  -webkit-mask-image: linear-gradient(to right, transparent 0, #000 22px);
  mask-image: linear-gradient(to right, transparent 0, #000 22px);
}
.cp-kc-tabs.is-scroll-left.is-scroll-right {
  -webkit-mask-image: linear-gradient(to right, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%);
  mask-image: linear-gradient(to right, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%);
}
.cp-kc-tab {
  flex: 1 0 auto;
  height: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: var(--gem-muted);
  font-family: var(--font-sans);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.14s, color 0.14s;
}
.cp-kc-tab.active {
  background: var(--primary);
  color: var(--primary-ink);
}
.cp-kc-tab:focus-visible {
  outline: 2px solid var(--gem-ring, var(--primary));
  outline-offset: -2px;
}
.cp-kc-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #555 #252525;
}
.cp-kc-tabpane {
  display: none;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}
.cp-kc-tabpane.active {
  display: flex;
}

/* Layer / Net rows */
.cp-kc-layer-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 3px 8px;
  cursor: pointer;
  user-select: none;
  border-left: 2px solid transparent;
}
.cp-kc-layer-row:hover {
  background: #36383B;
}
.cp-kc-layer-row.active {
  background: #1F4E8C;
  border-left-color: #60A5FA;
  color: #FFFFFF;
}
.cp-kc-layer-row.cp-sb-row {
  padding: 0 8px;
  gap: 6px;
  cursor: default;
}
.cp-kc-layer-row.cp-sb-row > .cp-sb-row-btn {
  padding: 3px 0;
}
.cp-sb-row-btn {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  padding: 3px 8px;
  background: transparent;
  border: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  user-select: none;
  border-radius: 3px;
}
.cp-sb-row-btn:focus-visible,
.cp-tree-root:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: -2px;
  border-radius: 3px;
}
.cp-kc-arrow {
  width: 10px;
  font-size: 10px;
  color: #93C5FD;
  text-align: center;
  flex-shrink: 0;
}
.cp-kc-swatch {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  border: 1px solid rgba(255, 255, 255, 0.25);
  flex-shrink: 0;
}
.cp-kc-swatch-pick {
  position: relative;
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 2px;
  border: 1px solid rgba(255, 255, 255, 0.38);
  flex-shrink: 0;
  cursor: pointer;
  overflow: hidden;
  transition: transform 0.1s ease, box-shadow 0.12s ease;
}
.cp-kc-swatch-pick:hover {
  transform: scale(1.18);
  box-shadow: 0 0 0 1.5px rgba(96, 165, 250, 0.9);
}
.cp-kc-swatch-pick:has(input:focus-visible) {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
  transform: scale(1.18);
}
.cp-kc-swatch-pick input[type="color"] {
  position: absolute;
  inset: -4px;
  width: calc(100% + 8px);
  height: calc(100% + 8px);
  opacity: 0;
  cursor: pointer;
  border: none;
  padding: 0;
}
.cp-3d-layers-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.cp-3d-layers-head .cp-kc-sec-summary {
  width: auto;
  flex: 1 1 auto;
}
.cp-3d-reset-colors {
  height: var(--ui-btn-height, 36px);
  box-sizing: border-box;
  flex: 1 1 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--gem-surface);
  border: 1px solid var(--gem-border);
  color: var(--gem-ink);
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  padding: 0 10px;
  border-radius: 8px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.14s, border-color 0.14s;
}
.cp-3d-reset-colors:hover {
  background: var(--gem-hover);
  border-color: var(--gem-ring);
}
.cp-3d-reset-colors[hidden] {
  display: none;
}
.cp-sch-hier-sec[hidden],
.cp-kc-chk[hidden] {
  display: none !important;
}
.cp-kc-eye {
  background: transparent;
  border: none;
  padding: 0 2px;
  color: #D1D5DB;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  opacity: 0.9;
  flex-shrink: 0;
}
.cp-kc-eye.off {
  opacity: 0.32;
}
.cp-kc-eye:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 1px;
  border-radius: 3px;
  opacity: 1;
}
.cp-kc-eye svg {
  width: 14px;
  height: 14px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
}
.cp-kc-lname {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: 11.5px;
}

/* Objects tab sliders — equal vertical spacing across all rows */
.cp-kc-obj-row {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  min-height: 30px;
  padding: 0 8px;
  box-sizing: border-box;
}
.cp-kc-obj-row:hover {
  background: #333538;
}
.cp-kc-obj-lbl {
  flex: 1;
  font-size: 12px;
  line-height: 1.2;
  color: #E5E7EB;
}
.cp-kc-slider {
  width: 78px;
  height: 16px;
  margin: 0;
  accent-color: #2E75D3;
  cursor: pointer;
}

/* Collapsible sections inside KiCad sidebars */
.cp-kc-sec {
  border-top: 1px solid #3D3D3D;
  padding: 6px 8px;
  flex-shrink: 0;
}
.cp-kc-sec summary,
.cp-kc-sec-summary {
  list-style: none;
  cursor: pointer;
  font-weight: 600;
  font-size: 11.5px;
  color: #E5E7EB;
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 2px 0;
  user-select: none;
  width: 100%;
  background: transparent;
  border: none;
  text-align: left;
  font-family: inherit;
  flex-shrink: 0;
}
.cp-kc-sec summary::-webkit-details-marker { display: none; }
.cp-kc-sec summary::before,
.cp-kc-sec-summary::before {
  content: "▸";
  font-size: 10px;
  color: var(--ink-muted);
}
.cp-kc-sec[open] summary::before,
.cp-kc-sec.open > .cp-kc-sec-summary::before {
  content: "▾";
}
.cp-kc-opt-lbl {
  font-size: 11px;
  color: #B6BCC6;
  margin: 5px 0 3px;
}
.cp-kc-radios {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 5px;
  margin-bottom: 6px;
}
.cp-kc-radios label,
.cp-kc-chk {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 28px;
  padding: 3px 7px;
  box-sizing: border-box;
  border-radius: 6px;
  border: 1px solid #757A82;
  background: #222426;
  font-size: 11.5px;
  line-height: 1.2;
  color: #F3F4F6;
  cursor: pointer;
  user-select: none;
  transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease;
}
.cp-kc-chk {
  display: flex;
  width: 100%;
  gap: 6px;
  padding: 4px 8px;
}
.cp-kc-radios input,
.cp-kc-chk input,
.cp-kc-filter-grid input {
  margin: 0;
  flex-shrink: 0;
  accent-color: #60A5FA;
  cursor: pointer;
}
.cp-kc-radios input:focus-visible,
.cp-kc-chk input:focus-visible,
.cp-kc-filter-grid input:focus-visible {
  outline: none;
}
.cp-kc-sel-dark {
  width: 100%;
  padding: 4px 6px;
  border-radius: 4px;
  border: 1px solid #4A4D52;
  background: #1E1F22;
  color: #E5E7EB;
  font-size: 11.5px;
  margin-bottom: 6px;
  cursor: pointer;
}
.cp-kc-filter-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 5px 6px;
  padding-top: 4px;
}
.cp-kc-filter-grid label {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  min-height: 28px;
  padding: 4px 7px;
  box-sizing: border-box;
  border-radius: 6px;
  border: 1px solid #757A82;
  background: #222426;
  font-size: 11px;
  line-height: 1.2;
  color: #F3F4F6;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  user-select: none;
  transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease;
}
.cp-kc-radios label:hover,
.cp-kc-chk:hover,
.cp-kc-filter-grid label:hover {
  background: #35393F;
  border-color: #8B95A5;
  color: #FFFFFF;
}
.cp-kc-radios label:has(input:checked),
.cp-kc-chk:has(input:checked),
.cp-kc-filter-grid label:has(input:checked) {
  background: #1B3B66;
  border-color: #60A5FA;
  color: #F8FAFC;
}
.cp-kc-radios label:has(input:checked):hover,
.cp-kc-chk:has(input:checked):hover,
.cp-kc-filter-grid label:has(input:checked):hover {
  background: #21487D;
  border-color: #93C5FD;
  color: #FFFFFF;
}
.cp-kc-radios label:has(input:focus-visible),
.cp-kc-chk:has(input:focus-visible),
.cp-kc-filter-grid label:has(input:focus-visible) {
  outline: 2px solid var(--gem-ring);
  outline-offset: 1px;
}

/* SCH Properties Inspector (read-only project data) */
.cp-sch-props-wrap {
  flex: 1 1 54%;
  min-height: 48px;
  overflow-y: auto;
}
.cp-sch-subhead {
  padding: 4px 8px;
  font-weight: 600;
  font-size: 12px;
  color: #F3F4F6;
  background: #262626;
  border-bottom: 1px solid #363636;
  flex-shrink: 0;
}
.cp-subhead-toggle {
  display: flex;
  align-items: center;
  gap: 5px;
  width: 100%;
  border: none;
  border-bottom: 1px solid #363636;
  text-align: left;
  font-family: inherit;
  cursor: pointer;
  user-select: none;
}
.cp-subhead-toggle::before {
  content: "▸";
  font-size: 10px;
  color: var(--ink-muted);
}
.cp-subhead-toggle.open::before {
  content: "▾";
}
.cp-prop-grp {
  border-bottom: 1px solid #353535;
}
.cp-prop-grp summary {
  list-style: none;
  cursor: pointer;
  padding: 4px 8px;
  font-weight: 600;
  font-size: 11.5px;
  color: #E5E7EB;
  background: #2C2C2C;
  display: flex;
  align-items: center;
  gap: 5px;
  user-select: none;
}
.cp-prop-grp summary::-webkit-details-marker { display: none; }
.cp-prop-grp summary::before { content: "▸"; font-size: 10px; color: var(--ink-muted); }
.cp-prop-grp[open] summary::before { content: "▾"; }
.cp-prop-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding: 3px 8px;
  border-bottom: 1px solid var(--line, #303030);
  font-size: 11px;
  line-height: 1.35;
}
.cp-prop-k {
  color: var(--ink-muted, #9CA3AF);
  flex: 0 0 auto;
  white-space: nowrap;
}
.cp-prop-v {
  color: var(--ink, #F3F4F6);
  font-family: var(--font-mono);
  font-size: 10.5px;
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}
.cp-empty-state {
  padding: 12px;
  color: var(--ink-muted);
  line-height: 1.5;
}
.cp-helper-text {
  padding: 8px;
  color: var(--ink-muted);
  font-size: 11px;
  line-height: 1.45;
}
.cp-meta-muted {
  color: var(--ink-muted);
}
.cp-prop-tbl {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
  background: #232323;
}
.cp-prop-tbl td {
  padding: 3px 6px;
  border-top: 1px solid #323232;
  vertical-align: middle;
}
.cp-prop-tbl td:first-child {
  width: 44%;
  color: #CBD5E1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 110px;
}
.cp-prop-tbl td:last-child {
  color: #F8FAFC;
  font-family: var(--font-mono);
  word-break: break-word;
  border-left: 1px solid #323232;
}
.cp-kc-link-btn {
  padding: 1px 6px;
  border-radius: 3px;
  border: 1px solid #4B5563;
  background: #374151;
  color: #F3F4F6;
  font-family: var(--font-mono);
  font-size: 10.5px;
  cursor: pointer;
}
.cp-kc-link-btn:hover {
  background: #2E75D3;
  border-color: #60A5FA;
}
.cp-sel-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  border-radius: 4px;
  background: #1F4E8C;
  border: 1px solid #60A5FA;
  color: #FFFFFF;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
}
.cp-sel-chip button {
  background: transparent;
  border: none;
  color: #CBD5E1;
  cursor: pointer;
  padding: 0 2px;
  font-size: 11px;
  line-height: 1;
}
.cp-sel-chip button:hover {
  color: #FFFFFF;
}

/* Schematic Hierarchy tree */
.cp-sch-hier-sec {
  display: flex;
  flex-direction: column;
  flex: 0 1 34%;
  min-height: 0;
  overflow: hidden;
}
.cp-sch-hier-sec:not(.open) {
  flex: 0 0 auto;
}
.cp-sch-hier-wrap {
  flex: 1 1 auto;
  min-height: 0;
  display: block;
  overflow-y: auto;
  overflow-x: hidden;
}
.cp-sch-hier-wrap[hidden] {
  display: none;
}
.cp-tree-root {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 4px 8px;
  border: none;
  background: transparent;
  text-align: left;
  font-family: inherit;
  font-weight: 600;
  font-size: 11.5px;
  color: #E5E7EB;
  cursor: pointer;
  user-select: none;
}
.cp-tree-root:hover {
  background: #36383B;
}
.cp-tree-node {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px 3px 20px;
  font-size: 11.5px;
  color: #D1D5DB;
  cursor: pointer;
  user-select: none;
}
.cp-tree-node.cp-sb-row {
  padding: 0;
  cursor: default;
}
.cp-tree-node.cp-sb-row > .cp-sb-row-btn {
  padding: 3px 10px 3px 20px;
}
.cp-tree-node:hover {
  background: #36383B;
}
.cp-tree-node.active {
  background: #EAECEF;
  color: #111827;
  font-weight: 600;
}
.cp-tree-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #6B7280;
  flex-shrink: 0;
}
.cp-tree-node.active .cp-tree-dot {
  background: #0EA5E9;
}

/* Pane telemetry footers */
.cp-kc-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 3px 10px;
  background: #232528;
  border-top: 1px solid #3B3E42;
  color: #CBD5E1;
  font-family: var(--font-mono);
  font-size: 11px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex-shrink: 0;
}

.cp-tooltip {
  position: absolute;
  pointer-events: none;
  z-index: 20;
  padding: 5px 9px;
  border-radius: 4px;
  background: rgba(15, 23, 42, 0.94);
  color: #F8FAFC;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.35;
  border: 1px solid rgba(255, 255, 255, 0.18);
  white-space: nowrap;
  display: none;
}
.cp-pcb-hint {
  position: absolute;
  left: 12px;
  bottom: 12px;
  z-index: 15;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  max-width: calc(100% - 24px);
  padding: 6px 10px;
  border-radius: 4px;
  background: rgba(15, 23, 42, 0.94);
  border: 1px solid rgba(250, 204, 21, 0.45);
  color: #F8FAFC;
  font-family: var(--font-mono);
  font-size: 11.5px;
}
.cp-pcb-hint[hidden] {
  display: none;
}
.cp-hint-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.25);
  background: rgba(255, 255, 255, 0.12);
  color: #FFFFFF;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.cp-hint-btn:hover {
  background: #2E75D3;
}
.cp-split[data-split-dir="horizontal"] {
  flex-direction: column;
}
.cp-split[data-split-dir="horizontal"] .cp-pane {
  min-width: 0;
  min-height: 0;
  width: 100%;
  height: auto;
}
.cp-split[data-split-dir="horizontal"] .cp-pane-left {
  flex: 0 0 50%;
}
.cp-split[data-split-dir="horizontal"] .cp-pane-right {
  flex: 1 1 50%;
}
.cp-split[data-split-dir="horizontal"] .cp-splitter {
  flex: 0 0 6px;
  width: 100%;
  height: 6px;
  border-left: none;
  border-right: none;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  cursor: default;
  pointer-events: none;
}
.cp-split[data-split-dir="horizontal"] .cp-splitter > .cp-splitter-controls {
  display: none !important;
}
.cp-split:not([data-view-mode="split"]) .cp-pane-right,
.cp-split:not([data-view-mode="split"]) .cp-splitter {
  display: none !important;
}
.cp-split:not([data-view-mode="split"]) .cp-pane-left {
  flex: 1 1 100% !important;
  min-width: 0;
}
@media (max-width: 760px) {
  .cp-pane {
    min-width: 0;
  }
  .cp-kc-sidebar {
    width: 210px;
    min-width: 0;
    flex: 0 0 210px;
  }
  .cp-3d-viewcube-wrap {
    width: 96px;
    height: 96px;
    top: 8px;
    right: 8px;
  }
}

/* ── LIVE AR VIEW & SETUP MODAL ───────────────────────────────────────── */
.ar-fps-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  border: 1px solid var(--line);
  background: var(--surface-variant);
  color: var(--ink-muted);
  user-select: none;
  white-space: nowrap;
}
.ar-fps-badge::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ink-muted);
  opacity: 0.5;
}
.ar-fps-badge.live {
  border-color: rgba(16, 185, 129, 0.55);
  background: rgba(16, 185, 129, 0.16);
  color: #34d399;
}
:root[data-theme="light"] .ar-fps-badge.live,
:root[data-theme="papal"] .ar-fps-badge.live {
  color: #047857;
  background: rgba(16, 185, 129, 0.14);
}
.ar-fps-badge.live::before {
  background: #10b981;
  opacity: 1;
  box-shadow: 0 0 6px rgba(16, 185, 129, 0.8);
}

#cp-ar-viewport {
  position: relative;
  overflow: hidden;
  background: #0b0d10;
}
#cp-ar-video {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}
#cp-ar-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
  touch-action: none;
}
.ar-hud-bar {
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 6;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  pointer-events: none;
}
.ar-hud-pill {
  padding: 3px 8px;
  border-radius: 6px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  background: rgba(15, 23, 42, 0.78);
  color: #e2e8f0;
  border: 1px solid rgba(148, 163, 184, 0.28);
  backdrop-filter: blur(4px);
}
.ar-hud-pill.side-top { border-color: rgba(56, 189, 248, 0.6); color: #38bdf8; }
.ar-hud-pill.side-bot { border-color: rgba(251, 146, 60, 0.6); color: #fb923c; }
.ar-hud-pill.ok { border-color: rgba(52, 211, 153, 0.55); color: #34d399; }
.ar-hud-pill.warn { border-color: rgba(250, 204, 21, 0.55); color: #facc15; }

.ar-align-banner {
  position: absolute;
  bottom: 12px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 8;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.92);
  color: #f8fafc;
  border: 1px solid rgba(56, 189, 248, 0.65);
  font-size: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
  max-width: 92%;
}
.ar-align-banner[hidden] { display: none; }

.ar-perm-card {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 12;
  width: min(440px, 92%);
  max-height: 88%;
  overflow-y: auto;
  padding: 14px 16px;
  border-radius: 12px;
  background: rgba(15, 23, 42, 0.96);
  color: #f1f5f9;
  border: 1px solid rgba(248, 113, 113, 0.55);
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65);
  font-size: 12.5px;
  line-height: 1.45;
  backdrop-filter: blur(8px);
}
.ar-perm-card[hidden] { display: none; }
.ar-perm-card.is-ready { border-color: rgba(52, 211, 153, 0.65); }
.ar-perm-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.ar-perm-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #fca5a5;
}
.ar-perm-card.is-ready .ar-perm-title { color: #34d399; }
.ar-perm-close {
  border: none;
  background: transparent;
  color: #94a3b8;
  font-size: 18px;
  line-height: 1;
  width: 26px;
  height: 26px;
  border-radius: 6px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.ar-perm-close:hover { background: rgba(148, 163, 184, 0.16); color: #f8fafc; }
.ar-perm-summary {
  margin: 0 0 8px 0;
  color: #e2e8f0;
  font-size: 12px;
}
.ar-perm-steps {
  margin: 0 0 10px 0;
  padding-left: 18px;
  color: #cbd5e1;
  font-size: 12px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.ar-perm-steps strong { color: #f8fafc; }
.ar-perm-note {
  margin: 0 0 12px 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(56, 189, 248, 0.10);
  border: 1px solid rgba(56, 189, 248, 0.28);
  color: #bae6fd;
  font-size: 11.5px;
  line-height: 1.4;
}
.ar-perm-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.ar-perm-actions .ar-sb-btn {
  flex: 1 1 auto;
  min-width: 100px;
  justify-content: center;
}

.ar-sb-scroll {
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-items: stretch;
}
.ar-sb-section {
  border-top: none !important;
  border-bottom: 1px solid var(--line);
  padding: 0 !important;
  margin: 0;
  font-size: 11.5px;
  flex: 0 0 auto;
}
.ar-sb-section > summary {
  padding: 8px 10px;
  font-weight: 600;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  margin: 0;
}
.ar-sb-section > summary:hover {
  background: var(--gem-hover);
}
.ar-sb-body {
  padding: 2px 10px 10px;
}
.ar-sb-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 5px;
}
.ar-sb-btn-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 6px;
  margin-top: 6px;
}
.ar-sb-btn-grid .ar-sb-btn {
  width: 100%;
  min-width: 0;
}
.ar-sb-btn-full {
  width: 100%;
  margin-top: 6px;
}
.ar-sb-btn {
  height: var(--ui-btn-height, 36px);
  box-sizing: border-box;
  padding: 0 10px;
  border-radius: 8px;
  border: 1px solid var(--line-strong);
  background: var(--surface-variant);
  color: var(--ink);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  white-space: nowrap;
}
.ar-sb-btn:hover { background: var(--surface-elevated); }
.ar-sb-btn.primary,
.ar-sb-btn.active {
  background: var(--primary);
  color: var(--primary-ink);
  border-color: transparent;
}
.ar-sb-btn:disabled { opacity: 0.45; cursor: not-allowed; }
.ar-seg-compact {
  width: auto;
  min-width: 148px;
}
.ar-seg-compact .gem-seg-btn {
  font-size: 11.5px;
  padding: 0 8px;
}
#cp-ar-sidebar .ar-field select.ar-wide-sel {
  flex: 1 1 auto;
  min-width: 0;
  width: auto;
  max-width: 100%;
  height: var(--ui-btn-height, 36px);
  border-radius: 8px;
  padding: 0 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.ar-calib-hint {
  margin-top: 8px;
  font-size: 11.5px;
  line-height: 1.4;
  color: var(--gem-muted);
}
.ar-calib-explain {
  margin-top: 8px;
  padding: 8px 9px;
  border-radius: 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  font-size: 11px;
  line-height: 1.42;
  color: var(--ink);
}
.ar-calib-explain[hidden] { display: none; }
.ar-calib-explain-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 4px;
  font-weight: 700;
}
.ar-calib-badge {
  display: inline-flex;
  align-items: center;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
  color: #0b0d10;
}
.ar-calib-tech {
  color: var(--ink-muted);
  margin-top: 4px;
}
.ar-calib-scale {
  margin-top: 5px;
  padding-top: 4px;
  border-top: 1px dashed var(--line);
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--ink-muted);
}
.ar-sb-props-wrap {
  margin: 0 -10px -10px;
  max-height: 260px;
  overflow-y: auto;
  overflow-x: hidden;
  border-top: 1px solid var(--line);
}
.ar-sb-props-empty {
  padding: 6px 10px 10px;
  color: var(--ink-muted);
  line-height: 1.35;
}

/* Target Generators Popup Modal */
.gem-modal.ar-setup-modal {
  width: min(1060px, 96vw);
  max-width: 96vw;
  max-height: 92vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.gem-modal.ar-setup-modal .ar-sb-btn,
.gem-modal.ar-setup-modal .gem-btn {
  height: var(--ui-btn-height, 36px);
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 12px;
  font-size: 12.5px;
}
.ar-setup-pane {
  display: none;
  padding: 12px 16px 14px;
  overflow-y: auto;
  flex: 1 1 auto;
}
.ar-setup-pane.active { display: block; }
.ar-gen-grid > * {
  min-width: 0;
}

/* Desktop big-picture: tight 2-column settings grid on left (zero scrollbar), narrower preview on right */
.ar-gen-grid {
  display: grid;
  grid-template-columns: minmax(430px, 480px) minmax(260px, 1fr);
  gap: 14px;
  align-items: stretch;
}
.ar-gen-controls {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  align-content: start;
}
.ar-cam-controls {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.ar-gen-group {
  border: 1px solid var(--gem-border);
  border-radius: 8px;
  padding: 7px 9px;
  background: var(--surface);
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.ar-gen-group[hidden] { display: none; }
.ar-gen-group.span-2 {
  grid-column: 1 / -1;
}
.ar-gen-group-title {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--gem-muted);
  margin-bottom: 1px;
}
#cp-ar-viewport .cp-vp-watermark {
  opacity: 0.42;
  filter: drop-shadow(0 1px 4px rgba(0, 0, 0, 0.6));
}
.ar-board-type-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.ar-board-type-row .gem-seg.ar-gen-type-seg {
  flex: 1 1 auto;
  min-width: 0;
  width: auto;
}
.ar-field {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 5px;
  font-size: 11.5px;
}
.ar-field[hidden] { display: none; }
.ar-field:last-child { margin-bottom: 0; }
.ar-gen-group .ar-field { margin-bottom: 0; }
.ar-field label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--gem-ink);
  white-space: nowrap;
}
.ar-field input[type="number"],
.ar-field select {
  width: 78px;
  padding: 3px 6px;
  border-radius: 6px;
  border: 1px solid var(--gem-border);
  background: var(--gem-bg);
  color: var(--gem-ink);
  font-size: 11.5px;
  font-family: var(--font-mono);
  box-sizing: border-box;
}
.ar-field select.ar-wide-sel {
  width: 122px;
  font-family: var(--font-sans);
}
.ar-cam-controls .ar-field select.ar-wide-sel {
  width: 190px;
}
.ar-info-tip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  border: 1px solid var(--gem-border);
  color: var(--gem-muted);
  font-size: 10px;
  font-weight: 700;
  cursor: help;
  flex-shrink: 0;
}
.ar-info-tip:hover,
.ar-info-tip:focus-visible {
  border-color: var(--primary);
  color: var(--primary);
}
.ar-floating-tip {
  position: fixed;
  z-index: 99999;
  max-width: min(260px, calc(100vw - 24px));
  padding: 7px 10px;
  border-radius: 8px;
  background: var(--gem-tooltip-bg);
  color: var(--gem-tooltip-ink);
  font-family: var(--font-sans);
  font-size: 11.5px;
  font-weight: 400;
  line-height: 1.4;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.42);
  pointer-events: none;
}
.ar-floating-tip[hidden] { display: none; }

.ar-gen-preview-col {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.ar-gen-preview-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.ar-gen-fit-seg {
  width: auto !important;
  flex: 1 1 auto;
  max-width: 240px;
}
.ar-gen-stage {
  border: 1px solid var(--gem-border);
  border-radius: 10px;
  background: #1e293b;
  padding: 12px;
  flex: 1 1 auto;
  min-height: 310px;
  max-height: 52vh;
  overflow: auto;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ar-gen-stage.actual-mode {
  align-items: flex-start;
  justify-content: flex-start;
}
.ar-gen-stage canvas {
  box-shadow: 0 6px 20px rgba(0,0,0,0.45);
  background: #ffffff;
}
.ar-gen-meta {
  font-size: 11px;
  color: var(--gem-muted);
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.ar-gen-warn { color: #f87171; font-weight: 600; }

/* Mobile / narrow mode: preview cleanly below settings */
@media (max-width: 820px) {
  .ar-gen-grid {
    grid-template-columns: 1fr !important;
  }
  .ar-gen-stage {
    min-height: 260px;
    height: 320px;
    max-height: none;
  }
}
@media (max-width: 520px) {
  .ar-gen-controls {
    grid-template-columns: 1fr;
  }
  .ar-board-type-row {
    flex-direction: column;
    align-items: stretch;
  }
}
"""

CROSSPROBE_NAV_BTN = r"""              <button type="button" class="nav-menu-item" role="menuitemradio" aria-checked="false" data-tab="cross-probe" data-label="07 · Schematic ↔ PCB Cross-Probe">
                <span class="nav-menu-item-left"><span class="tab-idx">07</span> Schematic ↔ PCB Cross-Probe</span>
                <span class="nav-menu-dot" aria-hidden="true"></span>
              </button>"""

CROSSPROBE_PANEL_HTML = r"""
  <!-- TAB 7: SCHEMATIC <-> PCB CROSS-PROBE -->
  <section id="panel-cross-probe" class="panel" role="tabpanel">
    <div class="cp-workspace" id="cp-workspace">
      <div class="cp-split" id="cp-split">
        <!-- MAIN SLOT (LEFT in vertical split, TOP in horizontal split) -->
        <div class="cp-pane cp-pane-left" id="cp-pane-left">
          <!-- SCHEMATIC VIEW -->
          <div class="cp-view cp-view-sch" id="cp-view-sch" data-cp-view="sch" tabindex="0" role="region" aria-label="Schematic viewport">
            <div class="cp-pane-head">
              <div class="cp-controls">
                <div class="cp-pane-mode-wrap" data-view-owner="sch">
                  <button type="button" class="cp-mini-btn cp-pane-mode-btn" aria-haspopup="menu" aria-expanded="false" aria-label="SCH change pane mode">
                    <span class="cp-pane-mode-ico" aria-hidden="true">
                      <!-- Material Icons: design_services -->
                      <svg viewBox="0 0 24 24" fill="currentColor"><path d="M16.24 11.51l1.57-1.57-3.75-3.75-1.57 1.57-4.14-4.13c-.78-.78-2.05-.78-2.83 0l-1.9 1.9c-.78.78-.78 2.05 0 2.83l4.13 4.13L3 17.25V21h3.75l4.76-4.76 4.13 4.13c.95.95 2.23.6 2.83 0l1.9-1.9c.78-.78.78-2.05 0-2.83l-4.13-4.13zm-7.06-2.44L5.04 4.94l1.9-1.9 4.13 4.13-1.89 1.9zm10.8 9.91l-1.9 1.9-4.13-4.13 1.9-1.9 4.13 4.13z" /></svg>
                    </span>
                    <span class="cp-pane-mode-short">SCH</span>
                    <span class="cp-pane-mode-caret" aria-hidden="true">
                      <!-- Material Icons: arrow_drop_down -->
                      <svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 10l5 5 5-5z" /></svg>
                    </span>
                  </button>
                  <div class="cp-pane-mode-popup" role="menu" aria-label="Pane mode"></div>
                </div>
                <span class="cp-page-badge" id="cp-sch-page-lbl">Page —</span>
              </div>
              <div class="cp-controls">
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-sch-prev-page" title="Previous Schematic Page (⇧←)" aria-label="Previous Schematic Page" disabled>
                  <!-- Google Material Icons: arrow_back -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-sch-next-page" title="Next Schematic Page (⇧→)" aria-label="Next Schematic Page" disabled>
                  <!-- Google Material Icons: arrow_forward -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-sch-zoom-in" title="Zoom In" aria-label="Zoom In">
                  <!-- Google Material Icons: zoom_in -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zm2.5-4h-2v2H9v-2H7V9h2V7h1v2h2v1z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-sch-zoom-out" title="Zoom Out" aria-label="Zoom Out">
                  <!-- Google Material Icons: zoom_out -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zM7 9h5v1H7V9z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-sch-fit" title="Fit Page" aria-label="Fit Page">
                  <!-- Google Material Icons: fit_screen -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17 4h3c1.1 0 2 .9 2 2v2h-2V6h-3V4zM4 8V6h3V4H4c-1.1 0-2 .9-2 2v2h2zm16 8v2h-3v2h3c1.1 0 2-.9 2-2v-2h-2zM7 18H4v-2H2v2c0 1.1.9 2 2 2h3v-2zM18 8H6v8h12V8z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn active" id="cp-sch-panel-toggle" title="Show or hide Properties panel" aria-label="Show or hide Properties panel"></button>
              </div>
            </div>

            <div class="cp-pane-body">
              <!-- Left-hand KiCad Eeschema Panel -->
              <aside class="cp-kc-sidebar sch-left" id="cp-sch-sidebar" aria-label="KiCad Schematic Navigation">
                <div class="cp-kc-head">
                  <span>Properties</span>
                  <button type="button" class="cp-kc-close" id="cp-sch-sb-close" title="Hide panel">×</button>
                </div>
                <button type="button" class="cp-sch-subhead cp-subhead-toggle open" id="cp-sch-props-type" aria-expanded="true">Schematic Sheet</button>
                <div class="cp-sch-props-wrap cp-kc-scroll" id="cp-sch-props"></div>

                <div class="cp-kc-sec cp-sch-hier-sec open" id="cp-sch-hier-sec">
                  <button type="button" class="cp-kc-sec-summary" id="cp-sch-hier-toggle" aria-expanded="true">Schematic Hierarchy</button>
                  <div class="cp-sch-hier-wrap cp-kc-scroll" id="cp-sch-hierarchy" role="list" aria-labelledby="cp-sch-hier-toggle"></div>
                </div>

                <details class="cp-kc-sec" open>
                  <summary>Selection filter</summary>
                  <div class="cp-kc-filter-grid" id="cp-sch-filter">
                    <label><input type="checkbox" data-sf="symbols" checked /> Symbols</label>
                    <label><input type="checkbox" data-sf="wires" checked /> Wires</label>
                  </div>
                </details>
              </aside>
              <div class="cp-sb-resizer" id="cp-sch-sb-resizer" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize Schematic Properties panel" aria-controls="cp-sch-sidebar" aria-valuemin="256" aria-valuemax="600" aria-valuenow="256" aria-valuetext="256 pixels" title="Drag, click to cycle, or use Arrow keys to resize the Schematic Properties panel"></div>

              <!-- SCH Render Area -->
              <div class="cp-viewport" id="cp-sch-viewport">
                <canvas id="cp-sch-canvas"></canvas>
                <div class="cp-tooltip" id="cp-sch-tooltip"></div>
              </div>
            </div>

            <div class="cp-kc-footer" id="cp-sch-footer">
              <span>Sheet: —</span>
              <span>Z 1.00 | Page —</span>
            </div>
          </div>
        </div>

        <div class="cp-splitter" id="cp-splitter" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize split workspace panes" aria-controls="cp-pane-left cp-pane-right" aria-valuemin="20" aria-valuemax="80" aria-valuenow="50" aria-valuetext="50 percent" title="Drag, click to cycle, or use Arrow keys to resize workspace panes"></div>

        <!-- SECONDARY SLOT (RIGHT in vertical split, BOTTOM in horizontal split) -->
        <div class="cp-pane cp-pane-right" id="cp-pane-right">
          <!-- PCB LAYOUT VIEW -->
          <div class="cp-view cp-view-pcb" id="cp-view-pcb" data-cp-view="pcb" tabindex="0" role="region" aria-label="PCB layout viewport">
            <div class="cp-pane-head">
              <div class="cp-controls">
                <div class="cp-pane-mode-wrap" data-view-owner="pcb">
                  <button type="button" class="cp-mini-btn cp-pane-mode-btn" aria-haspopup="menu" aria-expanded="false" aria-label="PCB change pane mode">
                    <span class="cp-pane-mode-ico" aria-hidden="true">
                      <!-- Material Icons: memory -->
                      <svg viewBox="0 0 24 24" fill="currentColor"><path d="M15 9H9v6h6V9zm-2 4h-2v-2h2v2zm8-2V9h-2V7c0-1.1-.9-2-2-2h-2V3h-2v2h-2V3H9v2H7c-1.1 0-2 .9-2 2v2H3v2h2v2H3v2h2v2c0 1.1.9 2 2 2h2v2h2v-2h2v2h2v-2h2c1.1 0 2-.9 2-2v-2h2v-2h-2v-2h2zm-4 6H7V7h10v10z" /></svg>
                    </span>
                    <span class="cp-pane-mode-short">PCB</span>
                    <span class="cp-pane-mode-caret" aria-hidden="true">
                      <!-- Material Icons: arrow_drop_down -->
                      <svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 10l5 5 5-5z" /></svg>
                    </span>
                  </button>
                  <div class="cp-pane-mode-popup" role="menu" aria-label="Pane mode"></div>
                </div>
                <span class="cp-pane-title">
                  <span class="cp-layer-swatch" id="cp-layer-swatch"></span>
                  <span class="cp-layer-badge" id="cp-active-layer-lbl">—</span>
                </span>
              </div>
              <div class="cp-controls">
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-ruler" title="Measure distance (Ctrl+⇧+M)" aria-label="Measure distance" aria-pressed="false">
                  <!-- Google Material Icons: straighten -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 6H3c-1.1 0-2 .9-2 2v8c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm0 10H3V8h2v4h2V8h2v4h2V8h2v4h2V8h2v4h2V8h2v8z"/></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-prev-layer" title="Previous PCB Layer (⇧↑)" aria-label="Previous PCB Layer" disabled>
                  <!-- Google Material Icons: arrow_upward -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4 12l1.41 1.41L11 7.83V20h2V7.83l5.58 5.59L20 12l-8-8-8 8z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-next-layer" title="Next PCB Layer (⇧↓)" aria-label="Next PCB Layer" disabled>
                  <!-- Google Material Icons: arrow_downward -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 12l-1.41-1.41L13 16.17V4h-2v12.17l-5.58-5.59L4 12l8 8 8-8z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-zoom-in" title="Zoom In" aria-label="Zoom In">
                  <!-- Google Material Icons: zoom_in -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zm2.5-4h-2v2H9v-2H7V9h2V7h1v2h2v1z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-zoom-out" title="Zoom Out" aria-label="Zoom Out">
                  <!-- Google Material Icons: zoom_out -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zM7 9h5v1H7V9z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-pcb-fit" title="Fit board (Home)" aria-label="Fit board">
                  <!-- Google Material Icons: fit_screen -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17 4h3c1.1 0 2 .9 2 2v2h-2V6h-3V4zM4 8V6h3V4H4c-1.1 0-2 .9-2 2v2h2zm16 8v2h-3v2h3c1.1 0 2-.9 2-2v-2h-2zM7 18H4v-2H2v2c0 1.1.9 2 2 2h3v-2zM18 8H6v8h12V8z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn active" id="cp-pcb-panel-toggle" title="Show or hide Appearance panel" aria-label="Show or hide Appearance panel"></button>
              </div>
            </div>

            <div class="cp-pane-body">
              <!-- PCB Render Area -->
              <div class="cp-viewport" id="cp-pcb-viewport">
                <canvas id="cp-pcb-canvas"></canvas>
                <div class="cp-pcb-hint" id="cp-pcb-hint" hidden></div>
                <div class="cp-tooltip" id="cp-pcb-tooltip"></div>
              </div>

              <div class="cp-sb-resizer" id="cp-pcb-sb-resizer" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize PCB Appearance panel" aria-controls="cp-pcb-sidebar" aria-valuemin="256" aria-valuemax="600" aria-valuenow="256" aria-valuetext="256 pixels" title="Drag, click to cycle, or use Arrow keys to resize the PCB Appearance panel"></div>
              <!-- Right-hand KiCad Pcbnew Appearance Panel -->
              <aside class="cp-kc-sidebar pcb-right" id="cp-pcb-sidebar" aria-label="KiCad PCB Appearance">
                <div class="cp-kc-head">
                  <span>Appearance</span>
                  <button type="button" class="cp-kc-close" id="cp-pcb-sb-close" title="Hide panel">×</button>
                </div>
                <div class="cp-kc-tabs" id="cp-pcb-app-tabs" role="tablist" aria-label="PCB appearance tabs">
                  <button type="button" class="cp-kc-tab active" id="cp-pcb-tab-btn-layers" role="tab" aria-selected="true" aria-controls="cp-app-layers" tabindex="0" data-app-tab="layers">Layers</button>
                  <button type="button" class="cp-kc-tab" id="cp-pcb-tab-btn-objects" role="tab" aria-selected="false" aria-controls="cp-app-objects" tabindex="-1" data-app-tab="objects">Objects</button>
                  <button type="button" class="cp-kc-tab" id="cp-pcb-tab-btn-parts" role="tab" aria-selected="false" aria-controls="cp-app-parts" tabindex="-1" data-app-tab="parts">Parts</button>
                  <button type="button" class="cp-kc-tab" id="cp-pcb-tab-btn-nets" role="tab" aria-selected="false" aria-controls="cp-app-nets" tabindex="-1" data-app-tab="nets">Nets</button>
                  <button type="button" class="cp-kc-tab" id="cp-pcb-tab-btn-props" role="tab" aria-selected="false" aria-controls="cp-app-props" tabindex="-1" data-app-tab="props" title="Component and net properties">Props</button>
                </div>

                <!-- Appearance -> Layers -->
                <div class="cp-kc-tabpane active" id="cp-app-layers" role="tabpanel" aria-labelledby="cp-pcb-tab-btn-layers">
                  <div class="cp-kc-scroll" id="cp-kc-layers-list" role="list" aria-label="PCB layers"></div>

                  <details class="cp-kc-sec" open>
                    <summary>Layer Display Options</summary>
                    <div class="cp-kc-opt-lbl" id="cp-dim-lbl" data-hk-text="Not-active layers{hk:H}:">Not-active layers (H):</div>
                    <div class="cp-kc-radios" id="cp-dim-radios">
                      <label><input type="radio" name="cp-dim" value="normal" checked /> Normal</label>
                      <label><input type="radio" name="cp-dim" value="dim" /> Dim</label>
                      <label><input type="radio" name="cp-dim" value="hide" /> Hide</label>
                    </div>
                    <label class="cp-kc-chk" style="margin-bottom:6px;">
                      <input type="checkbox" id="cp-flip-board" /> <span id="cp-flip-board-lbl" data-hk-text="Flip board view{hk:V}">Flip board view (V)</span>
                    </label>
                    <div class="cp-kc-opt-lbl">Presets:</div>
                    <select id="cp-pcb-presets" class="cp-kc-sel-dark" aria-label="Layer presets">
                      <option value="">Select preset</option>
                      <option value="all_copper">All Copper Layers</option>
                      <option value="all">All Layers</option>
                      <option value="back_assy">Back Assembly View</option>
                      <option value="back">Back Layers</option>
                      <option value="front_assy">Front Assembly View</option>
                      <option value="front">Front Layers</option>
                      <option value="inner_copper">Inner Copper Layers</option>
                      <option value="none">No Layers</option>
                    </select>
                    <div class="cp-kc-opt-lbl">Viewports:</div>
                    <select id="cp-pcb-viewports" class="cp-kc-sel-dark" aria-label="Saved viewports">
                      <option value="">Viewports</option>
                      <option value="__save__">Save viewport</option>
                      <option value="__delete__">Delete viewport</option>
                    </select>
                  </details>

                  <details class="cp-kc-sec" open>
                    <summary>Selection filter</summary>
                    <div class="cp-kc-filter-grid" id="cp-pcb-filter">
                      <label><input type="checkbox" data-pf="all" checked /> All items</label>
                      <label><input type="checkbox" data-pf="footprints" checked /> Footprints</label>
                      <label><input type="checkbox" data-pf="tracks" checked /> Tracks</label>
                      <label><input type="checkbox" data-pf="pads" checked /> Pads</label>
                      <label><input type="checkbox" data-pf="vias" checked /> Vias</label>
                      <label><input type="checkbox" data-pf="zones" checked /> Zones</label>
                    </div>
                  </details>
                </div>

                <!-- Appearance -> Objects -->
                <div class="cp-kc-tabpane" id="cp-app-objects" role="tabpanel" aria-labelledby="cp-pcb-tab-btn-objects">
                  <div class="cp-kc-scroll" id="cp-kc-objects-list"></div>
                </div>

                <!-- Appearance -> Parts -->
                <div class="cp-kc-tabpane" id="cp-app-parts" role="tabpanel" aria-labelledby="cp-pcb-tab-btn-parts">
                  <div style="padding:4px 8px;">
                    <label for="cp-pcb-comp-filter" class="sr-only">Filter PCB components</label>
                    <input type="search" id="cp-pcb-comp-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter components..." />
                  </div>
                  <div class="cp-kc-scroll" id="cp-pcb-comp-list" role="list" aria-label="PCB components" style="flex:1 1 auto;"></div>
                </div>

                <!-- Appearance -> Nets -->
                <div class="cp-kc-tabpane" id="cp-app-nets" role="tabpanel" aria-labelledby="cp-pcb-tab-btn-nets">
                  <div style="padding:4px 8px;">
                    <label for="cp-net-filter" class="sr-only">Filter PCB nets</label>
                    <input type="search" id="cp-net-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter nets..." />
                  </div>
                  <div class="cp-kc-scroll" id="cp-kc-nets-list" role="list" aria-label="PCB nets" style="flex:1 1 55%;"></div>
                  <details class="cp-kc-sec" open>
                    <summary>Net Classes</summary>
                    <div id="cp-kc-netclasses"></div>
                  </details>
                  <details class="cp-kc-sec" open>
                    <summary>Net Display Options</summary>
                    <div class="cp-kc-opt-lbl">Net colors:</div>
                    <div class="cp-kc-radios" id="cp-netcolor-radios">
                      <label><input type="radio" name="cp-netcol" value="all" checked /> All</label>
                      <label><input type="radio" name="cp-netcol" value="highlighted" /> Highlighted</label>
                      <label><input type="radio" name="cp-netcol" value="none" /> None</label>
                    </div>
                    <div class="cp-kc-opt-lbl">Net labels:</div>
                    <div class="cp-kc-radios" id="cp-netlbl-radios">
                      <label><input type="radio" name="cp-netlbl" value="all" checked /> All</label>
                      <label><input type="radio" name="cp-netlbl" value="selected" /> Selected</label>
                      <label><input type="radio" name="cp-netlbl" value="none" /> None</label>
                    </div>
                  </details>
                </div>

                <!-- Appearance -> Properties (for PCB-only / PCB Layout view) -->
                <div class="cp-kc-tabpane" id="cp-app-props" role="tabpanel" aria-labelledby="cp-pcb-tab-btn-props">
                  <div class="cp-sch-subhead" id="cp-pcb-props-type">Board Info</div>
                  <div class="cp-sch-props-wrap cp-kc-scroll" id="cp-pcb-props"></div>
                </div>
              </aside>
            </div>

            <div class="cp-kc-footer" id="cp-pcb-footer">
              <span>Z 1.00 · X 0.00 mm · Y 0.00 mm · grid 1.00 mm</span>
              <span>Layer: —</span>
            </div>
          </div>
        </div>
      </div>

      <!-- HIDDEN POOL FOR UNMOUNTED VIEWS (3D MODEL & LIVE AR VIEW) -->
      <div class="cp-view-pool" id="cp-view-pool" aria-hidden="true">
        <!-- 3D MODEL VIEW (Dummy Blank Working Area) -->
        <div class="cp-view cp-view-3d" id="cp-view-3d" data-cp-view="3d" tabindex="0" role="region" aria-label="3D model viewport">
          <div class="cp-pane-head">
            <div class="cp-controls">
              <div class="cp-pane-mode-wrap" data-view-owner="3d">
                <button type="button" class="cp-mini-btn cp-pane-mode-btn" aria-haspopup="menu" aria-expanded="false" aria-label="3D change pane mode">
                  <span class="cp-pane-mode-ico" aria-hidden="true">
                    <!-- Google Material Symbols: 3d -->
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M5 20c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2h14c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H5zm0-2h14V6H5v12zm1.75-2.5H10c.69 0 1.25-.56 1.25-1.25v-1c0-.55-.35-1.02-.85-1.25.5-.23.85-.7.85-1.25v-1c0-.69-.56-1.25-1.25-1.25H6.75V10h3v1.25h-2v1.5h2V14h-3v1.5zm6 0h3c.83 0 1.5-.67 1.5-1.5v-4c0-.83-.67-1.5-1.5-1.5h-3v7zm1.5-1.5v-4h1.5v4h-1.5z" /></svg>
                  </span>
                  <span class="cp-pane-mode-short">3D</span>
                  <span class="cp-pane-mode-caret" aria-hidden="true">
                    <!-- Material Icons: arrow_drop_down -->
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 10l5 5 5-5z" /></svg>
                  </span>
                </button>
                <div class="cp-pane-mode-popup" role="menu" aria-label="Pane mode"></div>
              </div>
              <div class="cp-controls" id="cp-3d-view-seg" role="group" aria-label="3D camera &amp; spatial controls">
                <button type="button" class="cp-mini-btn cp-icon-btn active" data-3d-view="top" title="Top model view (T)" aria-label="Top model view (T)" data-hk-title="Top model view{hk:T}" data-hk-aria="Top model view{hk:T}">
                  <!-- Google Material Icons: vertical_align_top -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 11h3v10h2V11h3l-4-4-4 4zM4 3v2h16V3H4z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" data-3d-view="bottom" title="Bottom model view (B)" aria-label="Bottom model view (B)" data-hk-title="Bottom model view{hk:B}" data-hk-aria="Bottom model view{hk:B}">
                  <!-- Google Material Icons: vertical_align_bottom -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16 13h-3V3h-2v10H8l4 4 4-4zM4 19v2h16v-2H4z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn active" id="cp-3d-mode-orbit" data-3d-tool="orbit" aria-pressed="true" title="Orbit mode (O) · Left-drag / 1-finger drag" aria-label="Orbit mode (O)" data-hk-title="Orbit mode{hk:O} · Left-drag / 1-finger drag" data-hk-aria="Orbit mode{hk:O}">
                  <!-- Google Material Icons: 3d_rotation -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7.52 21.48C4.25 19.94 1.91 16.76 1.55 13H.05C.56 19.16 5.71 24 12 24l.66-.03-3.81-3.81-1.33 1.32zm.89-6.52c-.19 0-.37-.03-.52-.08-.16-.06-.29-.13-.4-.24-.11-.1-.2-.22-.26-.37-.06-.14-.09-.3-.09-.47h-1.3c0 .36.07.68.21.95.14.27.33.5.56.69.24.18.51.32.82.41.3.1.62.15.96.15.37 0 .72-.05 1.03-.15.32-.1.6-.25.83-.44s.42-.43.55-.72c.13-.29.2-.61.2-.97 0-.19-.02-.38-.07-.56-.05-.18-.12-.35-.23-.51-.1-.16-.24-.3-.4-.43-.17-.13-.37-.23-.61-.31.2-.09.37-.2.52-.33.15-.13.27-.27.37-.42.1-.15.17-.3.22-.46.05-.16.07-.32.07-.48 0-.36-.06-.68-.18-.96-.12-.28-.29-.51-.51-.69-.2-.19-.47-.33-.77-.43C9.1 8.05 8.76 8 8.39 8c-.36 0-.69.05-1 .16-.3.11-.57.26-.79.45-.21.19-.38.41-.51.67-.12.26-.18.54-.18.85h1.3c0-.17.03-.32.09-.45s.14-.25.25-.34c.11-.09.23-.17.38-.22.15-.05.3-.08.48-.08.4 0 .7.1.89.31.19.2.29.49.29.86 0 .18-.03.34-.08.49-.05.15-.14.27-.25.37-.11.1-.25.18-.41.24-.16.06-.36.09-.58.09H7.5v1.03h.77c.22 0 .42.02.6.07s.33.13.45.23c.12.11.22.24.29.4.07.16.1.35.1.57 0 .41-.12.72-.35.93-.23.23-.55.33-.95.33zm8.55-5.92c-.32-.33-.7-.59-1.14-.77-.43-.18-.92-.27-1.46-.27H12v8h2.3c.55 0 1.06-.09 1.51-.27.45-.18.84-.43 1.16-.76.32-.33.57-.73.74-1.19.17-.47.26-.99.26-1.57v-.4c0-.58-.09-1.1-.26-1.57-.18-.47-.43-.87-.75-1.2zm-.39 3.16c0 .42-.05.79-.14 1.13-.1.33-.24.62-.43.85-.19.23-.43.41-.71.53-.29.12-.62.18-.99.18h-.91V9.12h.97c.72 0 1.27.23 1.64.69.38.46.57 1.12.57 1.99v.4zM12 0l-.66.03 3.81 3.81 1.33-1.33c3.27 1.55 5.61 4.72 5.96 8.48h1.5C23.44 4.84 18.29 0 12 0z" /></svg>
                </button>
                <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-mode-pan" data-3d-tool="pan" aria-pressed="false" title="Pan mode (H) · Right-drag / 2-finger drag" aria-label="Pan mode (H)" data-hk-title="Pan mode{hk:H} · Right-drag / 2-finger drag" data-hk-aria="Pan mode{hk:H}">
                  <!-- Google Material Icons: open_with -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M10 9h4V6h3l-5-5-5 5h3v3zm-1 1H6V7l-5 5 5 5v-3h3v-4zm14 2l-5-5v3h-3v4h3v3l5-5zm-9 3h-4v3H7l5 5 5-5h-3v-3z" /></svg>
                </button>
              </div>
            </div>
            <div class="cp-controls">
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-ruler" title="Measure distance (Ctrl+⇧+M)" aria-label="Measure distance" aria-pressed="false">
                <!-- Google Material Icons: straighten -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 6H3c-1.1 0-2 .9-2 2v8c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm0 10H3V8h2v4h2V8h2v4h2V8h2v4h2V8h2v4h2V8h2v8z"/></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-xray" title="Set X-Ray mode ON or OFF (X)" aria-label="Set X-Ray mode ON or OFF (X)" data-hk-title="Set X-Ray mode ON or OFF{hk:X}" data-hk-aria="Set X-Ray mode ON or OFF{hk:X}" aria-pressed="false">
                <!-- Google Material Icons: visibility -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-zoom-in" title="Zoom In (+)" aria-label="Zoom In" data-hk-title="Zoom In{hk:+}">
                <!-- Google Material Icons: zoom_in -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zm2.5-4h-2v2H9v-2H7V9h2V7h1v2h2v1z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-zoom-out" title="Zoom Out (-)" aria-label="Zoom Out" data-hk-title="Zoom Out{hk:-}">
                <!-- Google Material Icons: zoom_out -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zM7 9h5v1H7V9z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-3d-fit" title="Fit Model (F / Home)" aria-label="Fit Model" data-hk-title="Fit Model{hk:F / =Home}">
                <!-- Google Material Icons: fit_screen -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17 4h3c1.1 0 2 .9 2 2v2h-2V6h-3V4zM4 8V6h3V4H4c-1.1 0-2 .9-2 2v2h2zm16 8v2h-3v2h3c1.1 0 2-.9 2-2v-2h-2zM7 18H4v-2H2v2c0 1.1.9 2 2 2h3v-2zM18 8H6v8h12V8z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn active" id="cp-3d-panel-toggle" title="Show or hide Appearance panel" aria-label="Show or hide Appearance panel"></button>
            </div>
          </div>

          <div class="cp-pane-body">
            <div class="cp-viewport cp-3d-viewport" id="cp-3d-viewport">
              <canvas id="cp-3d-canvas"></canvas>
              <canvas id="cp-3d-ruler-canvas"></canvas>
              <div class="cp-3d-viewcube-wrap" id="cp-3d-viewcube" aria-label="3D ViewCube navigation">
                <button type="button" class="cp-vc-home" id="cp-3d-vc-home" title="Set default Top view (Space)" aria-label="Set default Top view" data-hk-title="Set default Top view{hk:Space}">
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/></svg>
                </button>
                <button type="button" class="cp-vc-iso active" id="cp-3d-vc-iso" title="Isometric view is active (I / P). Click to change to Perspective view." aria-label="Change projection (I / P)" data-hk-aria="Change projection{hk:I / P}" aria-pressed="true">
                  <!-- Google Material Symbols: deployed_code -->
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M11 21.73 4.5 18a2 2 0 0 1-1-1.73V7.73a2 2 0 0 1 1-1.73L11 2.27a2 2 0 0 1 2 0L19.5 6a2 2 0 0 1 1 1.73v8.54a2 2 0 0 1-1 1.73L13 21.73a2 2 0 0 1-2 0zm0-2.31v-6.84L5.5 9.4v6.85L11 19.42zm2 0 5.5-3.17V9.4L13 12.58v6.84zm-1-8.57 5.45-3.15L12 4.55 6.55 7.7 12 10.85z" /></svg>
                </button>
                <svg class="cp-3d-viewcube-svg" id="cp-3d-viewcube-svg" viewBox="-56 -56 112 112" role="img" aria-label="Interactive 3D ViewCube"></svg>
                <div class="cp-vc-label" id="cp-3d-vc-tip" aria-live="polite"></div>
              </div>
              <div class="cp-vp-watermark" aria-hidden="true">
                <svg viewBox="0 0 32 32" fill="none">
                  <defs><linearGradient id="cp-wm-grad-3d" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="var(--xp-c1)"/><stop offset="50%" stop-color="var(--xp-c2)"/><stop offset="100%" stop-color="var(--xp-c3)"/></linearGradient></defs>
                  <path d="M4.5 11V7.2L7.2 4.5H11" stroke="var(--xp-c1)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M21 4.5H24.8L27.5 7.2V11" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M27.5 21V24.8L24.8 27.5H21" stroke="var(--xp-c3)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M11 27.5H7.2L4.5 24.8V21" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M16 4.5V9M16 23V27.5M4.5 16H9M23 16H27.5" stroke="var(--xp-tick)" stroke-width="2" stroke-linecap="round"/>
                  <path fill-rule="evenodd" clip-rule="evenodd" d="M16 11.2A4.8 4.8 0 1 1 16 20.8A4.8 4.8 0 1 1 16 11.2ZM16 14.2A1.8 1.8 0 1 0 16 17.8A1.8 1.8 0 1 0 16 14.2Z" fill="url(#cp-wm-grad-3d)"/>
                </svg>
                <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>
              </div>
              <div class="cp-tooltip" id="cp-3d-tooltip"></div>
              <div class="cp-pcb-hint" id="cp-3d-empty" hidden></div>
            </div>
            <div class="cp-sb-resizer" id="cp-3d-sb-resizer" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize 3D Model Appearance panel" aria-controls="cp-3d-sidebar" aria-valuemin="256" aria-valuemax="600" aria-valuenow="256" aria-valuetext="256 pixels" title="Drag, click to cycle, or use Arrow keys to resize the 3D Model Appearance panel"></div>
            <aside class="cp-kc-sidebar pcb-right" id="cp-3d-sidebar" aria-label="3D Appearance &amp; Properties">
              <div class="cp-kc-head">
                <span>Appearance</span>
                <button type="button" class="cp-kc-close" id="cp-3d-sb-close" title="Hide panel">×</button>
              </div>
              <div class="cp-kc-tabs" id="cp-3d-app-tabs" role="tablist" aria-label="3D appearance tabs">
                <button type="button" class="cp-kc-tab active" id="cp-3d-tab-btn-layers" role="tab" aria-selected="true" aria-controls="cp-3d-tab-layers" tabindex="0" data-3d-tab="layers">Layers</button>
                <button type="button" class="cp-kc-tab" id="cp-3d-tab-btn-parts" role="tab" aria-selected="false" aria-controls="cp-3d-tab-parts" tabindex="-1" data-3d-tab="parts">Parts</button>
                <button type="button" class="cp-kc-tab" id="cp-3d-tab-btn-nets" role="tab" aria-selected="false" aria-controls="cp-3d-tab-nets" tabindex="-1" data-3d-tab="nets">Nets</button>
                <button type="button" class="cp-kc-tab" id="cp-3d-tab-btn-props" role="tab" aria-selected="false" aria-controls="cp-3d-tab-props" tabindex="-1" data-3d-tab="props" title="3D &amp; Selection Properties">Props</button>
              </div>

              <!-- 3D Appearance -> Layers -->
              <div class="cp-kc-tabpane active" id="cp-3d-tab-layers" role="tabpanel" aria-labelledby="cp-3d-tab-btn-layers">
                <div class="cp-kc-scroll" id="cp-3d-layers-list" role="list" aria-label="3D PCB layers"></div>
                <details class="cp-kc-sec" id="cp-3d-layers-opts" open>
                  <summary>Layer Display Options</summary>
                  <label class="cp-kc-chk" style="margin:4px 0 4px;">
                    <input type="checkbox" id="cp-3d-xray-chk" /> <span id="cp-3d-xray-lbl" data-hk-text="X-Ray view{hk:X}">X-Ray view (X)</span>
                  </label>
                  <label class="cp-kc-chk" id="cp-3d-show-model-wrap" style="margin:2px 0 6px;" hidden>
                    <input type="checkbox" id="cp-3d-show-model" checked /> Show 3D model
                  </label>
                  <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:2px;">
                    <button type="button" class="cp-3d-reset-colors" id="cp-3d-show-all-layers" title="Show all PCB layers">Show All</button>
                    <button type="button" class="cp-3d-reset-colors" id="cp-3d-hide-all-layers" title="Hide all PCB layers">Hide All</button>
                    <button type="button" class="cp-3d-reset-colors" id="cp-3d-reset-colors" title="Set default 3D layer colors" hidden>Default Colors</button>
                  </div>
                </details>

                <details class="cp-kc-sec" open>
                  <summary>Selection filter</summary>
                  <div class="cp-kc-filter-grid" id="cp-3d-filter">
                    <label><input type="checkbox" data-pf="all" checked /> All items</label>
                    <label><input type="checkbox" data-pf="footprints" checked /> Footprints</label>
                    <label><input type="checkbox" data-pf="tracks" checked /> Tracks</label>
                    <label><input type="checkbox" data-pf="pads" checked /> Pads</label>
                    <label><input type="checkbox" data-pf="vias" checked /> Vias</label>
                    <label><input type="checkbox" data-pf="zones" checked /> Zones</label>
                  </div>
                </details>
              </div>

              <!-- 3D Appearance -> Parts -->
              <div class="cp-kc-tabpane" id="cp-3d-tab-parts" role="tabpanel" aria-labelledby="cp-3d-tab-btn-parts">
                <div style="padding:4px 8px;">
                  <label for="cp-3d-comp-filter" class="sr-only">Filter 3D components</label>
                  <input type="search" id="cp-3d-comp-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter components..." />
                </div>
                <div class="cp-kc-scroll" id="cp-3d-comp-list" role="list" aria-label="3D components" style="flex:1 1 auto;"></div>
              </div>

              <!-- 3D Appearance -> Nets -->
              <div class="cp-kc-tabpane" id="cp-3d-tab-nets" role="tabpanel" aria-labelledby="cp-3d-tab-btn-nets">
                <div style="padding:4px 8px;">
                  <label for="cp-3d-net-filter" class="sr-only">Filter 3D nets</label>
                  <input type="search" id="cp-3d-net-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter nets..." />
                </div>
                <div class="cp-kc-scroll" id="cp-3d-nets-list" role="list" aria-label="3D nets" style="flex:1 1 auto;"></div>
              </div>

              <!-- 3D Appearance -> Props (3D Properties when nothing selected) -->
              <div class="cp-kc-tabpane" id="cp-3d-tab-props" role="tabpanel" aria-labelledby="cp-3d-tab-btn-props">
                <div class="cp-sch-subhead" id="cp-3d-props-type">3D Model</div>
                <div class="cp-sch-props-wrap cp-kc-scroll" id="cp-3d-props"></div>
              </div>
            </aside>
          </div>

          <div class="cp-kc-footer" id="cp-3d-footer">
            <span>3D Model: —</span>
            <span>Iso · Perspective</span>
          </div>
        </div>

        <!-- LIVE AR VIEW (Dummy Blank Working Area) -->
        <div class="cp-view cp-view-ar" id="cp-view-ar" data-cp-view="ar" tabindex="0" role="region" aria-label="Live AR viewport">
          <div class="cp-pane-head">
            <div class="cp-controls">
              <div class="cp-pane-mode-wrap" data-view-owner="ar">
                <button type="button" class="cp-mini-btn cp-pane-mode-btn" aria-haspopup="menu" aria-expanded="false" aria-label="AR change pane mode">
                  <span class="cp-pane-mode-ico" aria-hidden="true">
                    <!-- Google Material Icons: view_in_ar -->
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M18.25 7.6l-5.5-3.18c-.46-.27-1.04-.27-1.5 0L5.75 7.6c-.46.27-.75.76-.75 1.3v6.35c0 .54.29 1.03.75 1.3l5.5 3.18c.46.27 1.04.27 1.5 0l5.5-3.18c.46-.27.75-.76.75-1.3V8.9c0-.54-.29-1.03-.75-1.3zM7 14.96v-4.62l4 2.32v4.61l-4-2.31zm5-4.03L8 8.61l4-2.31 4 2.31-4 2.32zm1 6.34v-4.61l4-2.32v4.62l-4 2.31zM3 4c0-.55.45-1 1-1h2V1H4C2.35 1 1 2.35 1 4v2h2V4zm1 17c-.55 0-1-.45-1-1v-2H1v2c0 1.65 1.35 3 3 3h2v-2H4zm16-20h-2v2h2c.55 0 1 .45 1 1v2h2V4c0-1.65-1.35-3-3-3zm1 19c0 .55-.45 1-1 1h-2v2h2c1.65 0 3-1.35 3-3v-2h-2v2z" /></svg>
                  </span>
                  <span class="cp-pane-mode-short">AR</span>
                  <span class="cp-pane-mode-caret" aria-hidden="true">
                    <!-- Material Icons: arrow_drop_down -->
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 10l5 5 5-5z" /></svg>
                  </span>
                </button>
                <div class="cp-pane-mode-popup" role="menu" aria-label="Pane mode"></div>
              </div>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-freeze" title="Start Live AR (F)" aria-label="Start or stop Live AR (F)" data-hk-aria="Start or stop Live AR{hk:F}" aria-pressed="false">
                <!-- Google Material Icons: play_arrow (idle/stopped state -> click to start) -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-torch" title="Camera light is OFF (T)" aria-label="Set camera light ON or OFF (T)" data-hk-aria="Set camera light ON or OFF{hk:T}" aria-pressed="false">
                <!-- Google Material Icons: flashlight_off (disabled state) -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M18 5V2H6v1.17L7.83 5H18zm-2 6 2-3V7H9.83L16 13.17V11zM2.81 2.81 1.39 4.22 8 10.83V22h8v-3.17l3.78 3.78 1.41-1.41L2.81 2.81z"/></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-setup" title="Target Generators" aria-label="Target Generators">
                <!-- Google Material Symbols: frame_inspect -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.85 12.85q.65-.65.65-1.6t-.65-1.6t-1.6-.65t-1.6.65t-.65 1.6t.65 1.6t1.6.65t1.6-.65m3.225 4.65l-2.625-2.625q-.5.325-1.062.475t-1.138.15q-1.775 0-3.012-1.237T7 11.25t1.238-3.012T11.25 7t3.013 1.238T15.5 11.25q0 .575-.162 1.138t-.488 1.062l2.65 2.65zM5 21q-.825 0-1.412-.587T3 19v-4h2v4h4v2zm10 0v-2h4v-4h2v4q0 .825-.587 1.413T19 21zM3 9V5q0-.825.588-1.412T5 3h4v2H5v4zm16 0V5h-4V3h4q.825 0 1.413.588T21 5v4z"/></svg>
              </button>
              <span class="ar-fps-badge" id="cp-ar-status">Idle</span>
            </div>
            <div class="cp-controls">
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-ruler" title="Measure distance (Ctrl+⇧+M)" aria-label="Measure distance" aria-pressed="false">
                <!-- Google Material Icons: straighten -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 6H3c-1.1 0-2 .9-2 2v8c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm0 10H3V8h2v4h2V8h2v4h2V8h2v4h2V8h2v4h2V8h2v8z"/></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-zoom-in" title="Zoom In" aria-label="Zoom In">
                <!-- Google Material Icons: zoom_in -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zm2.5-4h-2v2H9v-2H7V9h2V7h1v2h2v1z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-zoom-out" title="Zoom Out" aria-label="Zoom Out">
                <!-- Google Material Icons: zoom_out -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zM7 9h5v1H7V9z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-fit" title="Fit View" aria-label="Fit View">
                <!-- Google Material Icons: fit_screen -->
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17 4h3c1.1 0 2 .9 2 2v2h-2V6h-3V4zM4 8V6h3V4H4c-1.1 0-2 .9-2 2v2h2zm16 8v2h-3v2h3c1.1 0 2-.9 2-2v-2h-2zM7 18H4v-2H2v2c0 1.1.9 2 2 2h3v-2zM18 8H6v8h12V8z" /></svg>
              </button>
              <button type="button" class="cp-mini-btn cp-icon-btn" id="cp-ar-panel-toggle" title="Show or hide Appearance panel" aria-label="Show or hide Appearance panel"></button>
            </div>
          </div>

          <div class="cp-pane-body">
            <div class="cp-viewport" id="cp-ar-viewport">
              <video id="cp-ar-video" playsinline autoplay muted></video>
              <canvas id="cp-ar-canvas"></canvas>
              <div class="cp-tooltip" id="cp-ar-tooltip"></div>
              <div class="ar-hud-bar" id="cp-ar-hud" hidden>
                <span class="ar-hud-pill" id="cp-ar-hud-markers">Markers: 0</span>
                <span class="ar-hud-pill" id="cp-ar-hud-side">Side: Auto</span>
                <span class="ar-hud-pill" id="cp-ar-hud-align">PCB: Not aligned</span>
              </div>
              <div class="ar-align-banner" id="cp-ar-align-banner" hidden>
                <span id="cp-ar-align-prompt">Click the top-left corner of the physical PCB.</span>
                <button type="button" class="ar-sb-btn primary" id="cp-ar-align-confirm" hidden>Confirm</button>
                <button type="button" class="ar-sb-btn" id="cp-ar-align-cancel">Cancel</button>
              </div>
              <div class="ar-perm-card" id="cp-ar-perm-card" role="alert" hidden>
                <div class="ar-perm-head">
                  <span class="ar-perm-title" id="cp-ar-perm-title">Camera permission is necessary</span>
                  <button type="button" class="ar-perm-close" id="cp-ar-perm-close" title="Close" aria-label="Close">&times;</button>
                </div>
                <p class="ar-perm-summary" id="cp-ar-perm-summary"></p>
                <ol class="ar-perm-steps" id="cp-ar-perm-steps"></ol>
                <p class="ar-perm-note" id="cp-ar-perm-note"></p>
                <div class="ar-perm-actions">
                  <button type="button" class="ar-sb-btn primary" id="cp-ar-perm-retry">Try again</button>
                  <button type="button" class="ar-sb-btn" id="cp-ar-perm-copy-url">Copy Site URL</button>
                  <button type="button" class="ar-sb-btn" id="cp-ar-perm-reload" hidden>Load again and clear cache</button>
                </div>
              </div>
              <div class="cp-vp-watermark" id="cp-ar-watermark" aria-hidden="true">
                <svg viewBox="0 0 32 32" fill="none">
                  <defs><linearGradient id="cp-wm-grad-ar" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="var(--xp-c1)"/><stop offset="50%" stop-color="var(--xp-c2)"/><stop offset="100%" stop-color="var(--xp-c3)"/></linearGradient></defs>
                  <path d="M4.5 11V7.2L7.2 4.5H11" stroke="var(--xp-c1)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M21 4.5H24.8L27.5 7.2V11" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M27.5 21V24.8L24.8 27.5H21" stroke="var(--xp-c3)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M11 27.5H7.2L4.5 24.8V21" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <path d="M16 4.5V9M16 23V27.5M4.5 16H9M23 16H27.5" stroke="var(--xp-tick)" stroke-width="2" stroke-linecap="round"/>
                  <path fill-rule="evenodd" clip-rule="evenodd" d="M16 11.2A4.8 4.8 0 1 1 16 20.8A4.8 4.8 0 1 1 16 11.2ZM16 14.2A1.8 1.8 0 1 0 16 17.8A1.8 1.8 0 1 0 16 14.2Z" fill="url(#cp-wm-grad-ar)"/>
                </svg>
                <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>
              </div>
            </div>
            <div class="cp-sb-resizer" id="cp-ar-sb-resizer" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Resize Live AR Appearance panel" aria-controls="cp-ar-sidebar" aria-valuemin="256" aria-valuemax="600" aria-valuenow="256" aria-valuetext="256 pixels" title="Drag, click to cycle, or use Arrow keys to resize the Live AR Appearance panel"></div>
            <aside class="cp-kc-sidebar" id="cp-ar-sidebar" aria-label="Live AR Appearance">
              <div class="cp-kc-head">
                <span>Appearance</span>
                <button type="button" class="cp-kc-close" id="cp-ar-sb-close" title="Hide panel">×</button>
              </div>
              <div class="cp-kc-tabs" id="cp-ar-app-tabs" role="tablist" aria-label="Live AR appearance tabs">
                <button type="button" class="cp-kc-tab active" id="cp-ar-tab-btn-ar" role="tab" aria-selected="true" aria-controls="cp-ar-tab-ar" tabindex="0" data-ar-tab="ar">Live AR</button>
                <button type="button" class="cp-kc-tab" id="cp-ar-tab-btn-parts" role="tab" aria-selected="false" aria-controls="cp-ar-tab-parts" tabindex="-1" data-ar-tab="parts">Parts</button>
                <button type="button" class="cp-kc-tab" id="cp-ar-tab-btn-nets" role="tab" aria-selected="false" aria-controls="cp-ar-tab-nets" tabindex="-1" data-ar-tab="nets">Nets</button>
                <button type="button" class="cp-kc-tab" id="cp-ar-tab-btn-props" role="tab" aria-selected="false" aria-controls="cp-ar-tab-props" tabindex="-1" data-ar-tab="props" title="Component &amp; Net Properties">Props</button>
              </div>

              <!-- Live AR -> Live AR -->
              <div class="cp-kc-tabpane active" id="cp-ar-tab-ar" role="tabpanel" aria-labelledby="cp-ar-tab-btn-ar">
                <div class="cp-kc-scroll ar-sb-scroll">
                  <details class="cp-kc-sec ar-sb-section" open>
                    <summary>Overlay Display</summary>
                    <div class="ar-sb-body">
                      <label class="cp-kc-chk" style="margin-bottom:4px;"><input type="checkbox" id="ar-opt-markers" checked /> Show ArUco markers</label>
                      <label class="cp-kc-chk" style="margin-bottom:4px;"><input type="checkbox" id="ar-opt-outline" checked /> Show PCB outline</label>
                      <label class="cp-kc-chk" style="margin-bottom:4px;"><input type="checkbox" id="ar-opt-current-side-only" /> Show active side only</label>
                      <div class="ar-sb-row" style="margin-top:4px;">
                        <label for="ar-opt-opacity">Highlight opacity</label>
                        <input type="range" id="ar-opt-opacity" min="25" max="100" value="88" style="width:96px;" />
                      </div>
                    </div>
                  </details>
                  <details class="cp-kc-sec ar-sb-section" open>
                    <summary>Selection filter</summary>
                    <div class="ar-sb-body">
                      <div class="cp-kc-filter-grid" id="cp-ar-filter">
                        <label><input type="checkbox" data-pf="all" checked /> All items</label>
                        <label><input type="checkbox" data-pf="footprints" checked /> Footprints</label>
                        <label><input type="checkbox" data-pf="tracks" checked /> Tracks</label>
                        <label><input type="checkbox" data-pf="pads" checked /> Pads</label>
                        <label><input type="checkbox" data-pf="vias" checked /> Vias</label>
                        <label><input type="checkbox" data-pf="zones" checked /> Zones</label>
                      </div>
                    </div>
                  </details>
                  <details class="cp-kc-sec ar-sb-section" open>
                    <summary>Tracking &amp; Board Side</summary>
                    <div class="ar-sb-body">
                      <div class="ar-sb-row"><span>Engine</span><span id="ar-sb-engine" style="font-family:var(--font-mono);">OpenCV.js (Offline)</span></div>
                      <div class="ar-sb-row"><span>Calibration</span><span id="ar-sb-calib" style="font-family:var(--font-mono);">Uncalibrated</span></div>
                      <div class="ar-sb-row"><span>Markers</span><span id="ar-sb-markers" style="font-family:var(--font-mono);">0</span></div>
                      <div class="ar-sb-row">
                        <span>Board Side</span>
                        <div class="gem-seg ar-seg-compact" id="ar-side-seg" role="group" aria-label="Board side">
                          <button type="button" class="gem-seg-btn active" data-ar-side="auto">Auto</button>
                          <button type="button" class="gem-seg-btn" data-ar-side="top">Top</button>
                          <button type="button" class="gem-seg-btn" data-ar-side="bottom">Bot</button>
                        </div>
                      </div>
                      <div class="ar-sb-row"><span>Detected</span><span id="ar-sb-detected-side" style="font-family:var(--font-mono);">—</span></div>
                    </div>
                  </details>
                  <details class="cp-kc-sec ar-sb-section" open>
                    <summary>PCB-to-Mat Registration</summary>
                    <div class="ar-sb-body">
                      <div style="color:var(--ink-muted);margin-bottom:6px;line-height:1.35;">Put the PCB on the ArUco grid. Start Live AR. Then, align the PCB with corners or the PCB contour.</div>
                      <div class="ar-sb-btn-grid">
                        <button type="button" class="ar-sb-btn" id="ar-btn-align-2" aria-pressed="false" title="Click the top-left and top-right corners of the physical PCB.">2 corners</button>
                        <button type="button" class="ar-sb-btn" id="ar-btn-align-4" aria-pressed="false" title="Click all four corners of the physical PCB in clockwise sequence.">4 corners</button>
                        <button type="button" class="ar-sb-btn" id="ar-btn-align-shape" aria-pressed="false" title="Drag the PCB contour onto the board. Scroll or pinch to scale (0.5%). Hold Shift and scroll to turn (0.5°).">PCB shape</button>
                        <button type="button" class="ar-sb-btn" id="ar-btn-recheck-side" title="Do visual top/bottom side detection again.">Detect side</button>
                      </div>
                      <button type="button" class="ar-sb-btn ar-sb-btn-full" id="ar-btn-align-reset" data-hk-text="Clear alignment{hk:R}">Clear alignment (R)</button>
                      <label class="cp-kc-chk" style="margin-top:8px;"><input type="checkbox" id="ar-opt-follow" checked /> Follow PCB movement on the mat</label>
                      <div class="ar-sb-row" style="margin-top:6px;">
                        <label for="ar-bot-start-id" title="Optional Start ID for a dedicated bottom-side mat. Set to -1 for visual detection only.">Bottom Mat Start ID</label>
                        <input type="number" id="ar-bot-start-id" value="-1" min="-1" max="999" style="width:62px;padding:2px 5px;border-radius:4px;border:1px solid var(--line-strong);background:var(--ground);color:var(--ink);font-family:var(--font-mono);font-size:11px;" />
                      </div>
                    </div>
                  </details>
                  <details class="cp-kc-sec ar-sb-section" open>
                    <summary>Camera Selection</summary>
                    <div class="ar-sb-body">
                      <div class="ar-field">
                        <label for="ar-setup-cam-select">Camera</label>
                        <select id="ar-setup-cam-select" class="ar-wide-sel"></select>
                      </div>
                      <button type="button" class="ar-sb-btn ar-sb-btn-full" id="ar-setup-cam-refresh">Update list</button>
                    </div>
                  </details>
                  <details class="cp-kc-sec ar-sb-section" id="ar-sec-calib" open>
                    <summary>ChArUco Camera Calibration</summary>
                    <div class="ar-sb-body">
                      <div style="font-size:11.5px;color:var(--gem-muted);line-height:1.4;margin-bottom:8px;">
                        Print the <strong>ChArUco calibration grid</strong> at <strong>100% scale</strong> on white matte paper. Capture 8 to 12 frames at different tilt angles. Then, click Calibrate to calculate the lens parameters.
                      </div>
                      <div class="ar-field">
                        <span>Status</span>
                        <span id="ar-calib-status" style="font-family:var(--font-mono);font-size:11px;">Uncalibrated</span>
                      </div>
                      <div class="ar-field">
                        <span>Captured frames</span>
                        <span id="ar-calib-count" style="font-family:var(--font-mono);font-size:11px;">0 / 10</span>
                      </div>
                      <div class="ar-sb-btn-grid">
                        <button type="button" class="ar-sb-btn primary" id="ar-calib-capture" data-hk-text="Capture frame{hk:C}" disabled>Capture frame (C)</button>
                        <button type="button" class="ar-sb-btn" id="ar-calib-compute" disabled>Calibrate</button>
                        <button type="button" class="ar-sb-btn" id="ar-calib-clear-samples">Clear samples</button>
                        <button type="button" class="ar-sb-btn" id="ar-calib-reset-saved">Clear calibration</button>
                      </div>
                      <div id="ar-setup-preview-hint" class="ar-calib-hint">
                        Start Live AR and point the camera at the printed 100%-scale ChArUco grid to capture frames.
                      </div>
                      <div id="ar-calib-explain" class="ar-calib-explain" hidden></div>
                    </div>
                  </details>
                </div>
              </div>

              <!-- Live AR -> Parts -->
              <div class="cp-kc-tabpane" id="cp-ar-tab-parts" role="tabpanel" aria-labelledby="cp-ar-tab-btn-parts">
                <div style="padding:4px 8px;">
                  <label for="cp-ar-comp-filter" class="sr-only">Filter Live AR components</label>
                  <input type="search" id="cp-ar-comp-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter components..." />
                </div>
                <div class="cp-kc-scroll" id="cp-ar-comp-list" role="list" aria-label="Live AR components" style="flex:1 1 auto;"></div>
              </div>

              <!-- Live AR -> Nets -->
              <div class="cp-kc-tabpane" id="cp-ar-tab-nets" role="tabpanel" aria-labelledby="cp-ar-tab-btn-nets">
                <div style="padding:4px 8px;">
                  <label for="cp-ar-net-filter" class="sr-only">Filter Live AR nets</label>
                  <input type="search" id="cp-ar-net-filter" class="cp-kc-sel-dark" style="margin-bottom:0;" placeholder="Filter nets..." />
                </div>
                <div class="cp-kc-scroll" id="cp-ar-nets-list" role="list" aria-label="Live AR nets" style="flex:1 1 auto;"></div>
              </div>

              <!-- Live AR -> Properties -->
              <div class="cp-kc-tabpane" id="cp-ar-tab-props" role="tabpanel" aria-labelledby="cp-ar-tab-btn-props">
                <div class="cp-sch-subhead" id="cp-ar-props-type">Board Info</div>
                <div class="cp-sch-props-wrap cp-kc-scroll" id="cp-ar-props"></div>
              </div>
            </aside>
          </div>

          <div class="cp-kc-footer" id="cp-ar-footer">
            <span>Live AR View</span>
            <span id="cp-ar-footer-status">Status: Idle</span>
          </div>
        </div>
      </div>
    </div>
  </section>
"""

CROSSPROBE_JS = r"""
(function initXprobeShortcuts() {
  if (window.__XPROBE_SHORTCUTS__) return;
  const STORAGE_KEY = 'sch_odb_viewer_shortcut_mode_v1';
  const VALID_MODES = new Set(['standard', 'alt-shift', 'off']);
  let currentMode = 'standard';
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (VALID_MODES.has(saved)) currentMode = saved;
  } catch (_) {}

  const SHIFT_DIGIT_FALLBACK = { '!': '1', '@': '2', '#': '3', '$': '4', '%': '5' };

  function normalizeCodeKey(e) {
    const code = typeof e.code === 'string' ? e.code : '';
    if (code) {
      const letterMatch = /^Key([A-Z])$/.exec(code);
      if (letterMatch) return letterMatch[1].toLowerCase();
      const digitMatch = /^(?:Digit|Numpad)([1-5])$/.exec(code);
      if (digitMatch) return digitMatch[1];
      if (code === 'Equal' || code === 'NumpadAdd') return '+';
      if (code === 'Minus' || code === 'NumpadSubtract') return '-';
      if (code === 'Slash') return '?';
      if (code === 'Space') return ' ';
    }
    const key = typeof e.key === 'string' ? e.key : '';
    if (!key) return '';
    if (key === ' ' || key === '\u00a0') return ' ';
    if (key === '+' || key === '=') return '+';
    if (key === '-' || key === '_') return '-';
    if (key === '?' || key === '/' || key === '\u00bf') return '?';
    if (key === '\u00c5' || key === '\u00e5') return 'a';
    if (/^[1-5]$/.test(key)) return key;
    if (SHIFT_DIGIT_FALLBACK[key]) return SHIFT_DIGIT_FALLBACK[key];
    if (/^[a-zA-Z]$/.test(key)) return key.toLowerCase();
    return '';
  }

  function resolveSingleKey(e) {
    if (!e || currentMode === 'off') return '';
    if (currentMode === 'alt-shift') {
      if (!(e.altKey && e.shiftKey && !e.ctrlKey && !e.metaKey)) return '';
      return normalizeCodeKey(e);
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return '';
    const key = typeof e.key === 'string' ? e.key : '';
    if (!key) return '';
    if (key === ' ') return ' ';
    if (key === '+' || key === '=') return '+';
    if (key === '-') return '-';
    if (key === '?') return '?';
    if (/^[1-5]$/.test(key)) return key;
    if (/^[a-zA-Z]$/.test(key)) return key.toLowerCase();
    return '';
  }

  const isMacShortcuts = /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent);
  const remapPrefix = isMacShortcuts ? '⌥⇧' : 'Alt+⇧+';

  function formatKey(baseKey, mode = currentMode) {
    if (!baseKey) return '';
    if (baseKey.startsWith('=')) return baseKey.slice(1);
    if (mode === 'off') return '';
    if (mode === 'alt-shift') return `${remapPrefix}${baseKey}`;
    return baseKey;
  }

  function formatHint(expr, mode = currentMode) {
    if (!expr) return '';
    const parts = String(expr).split(/\s*\/\s*/).map((p) => formatKey(p.trim(), mode)).filter(Boolean);
    return parts.length ? ` (${parts.join(' / ')})` : '';
  }

  function resolveHkTemplate(tpl, mode = currentMode) {
    return String(tpl || '').replace(/\{hk:([^}]+)\}/g, (_, expr) => formatHint(expr, mode));
  }

  function syncHints(mode = currentMode) {
    document.querySelectorAll('[data-hk-text]').forEach((el) => {
      el.textContent = resolveHkTemplate(el.getAttribute('data-hk-text'), mode);
    });
    document.querySelectorAll('[data-hk-title]').forEach((el) => {
      el.setAttribute('title', resolveHkTemplate(el.getAttribute('data-hk-title'), mode));
    });
    document.querySelectorAll('[data-hk-aria]').forEach((el) => {
      el.setAttribute('aria-label', resolveHkTemplate(el.getAttribute('data-hk-aria'), mode));
    });
  }

  window.__XPROBE_SHORTCUTS__ = {
    STORAGE_KEY,
    getMode: () => currentMode,
    setMode: (mode) => {
      currentMode = VALID_MODES.has(mode) ? mode : 'standard';
      return currentMode;
    },
    resolveSingleKey,
    formatKey,
    formatHint,
    syncHints,
  };
})();

(function initXprobeModalManager() {
  if (window.__XPROBE_MODAL_MANAGER__) return;

  const FOCUSABLE_SELECTOR = [
    'a[href]',
    'area[href]',
    'button:not([disabled])',
    'input:not([disabled]):not([type="hidden"])',
    'select:not([disabled])',
    'textarea:not([disabled])',
    'iframe',
    'summary',
    '[contenteditable]:not([contenteditable="false"])',
    '[tabindex]:not([tabindex="-1"])',
  ].join(',');

  const stack = [];

  function getShellEl() {
    return document.querySelector('.gem-shell');
  }

  function setLayerInert(el, isInert) {
    if (!el) return;
    if (isInert) {
      el.inert = true;
      el.setAttribute('inert', '');
      el.setAttribute('aria-hidden', 'true');
    } else {
      el.inert = false;
      el.removeAttribute('inert');
      el.removeAttribute('aria-hidden');
    }
  }

  function syncInertState() {
    const shell = getShellEl();
    if (stack.length === 0) {
      setLayerInert(shell, false);
      return;
    }
    setLayerInert(shell, true);
    for (let i = 0; i < stack.length; i++) {
      setLayerInert(stack[i].el, i !== stack.length - 1);
    }
  }

  function isElementFocusable(el) {
    if (!el || el.nodeType !== 1 || !el.isConnected) return false;
    if (el === document.body || el === document.documentElement) return false;
    if (el.disabled) return false;
    if (el.hidden || el.closest('[hidden], [inert], .gem-topbar-popup:not(.open)')) return false;
    const ti = el.getAttribute('tabindex');
    if (ti !== null && Number(ti) < 0) return false;
    const style = window.getComputedStyle(el);
    if (!style || style.display === 'none' || style.visibility === 'hidden' || style.visibility === 'collapse' || style.pointerEvents === 'none') {
      return false;
    }
    if (el.getClientRects().length === 0) return false;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return false;
    return true;
  }

  function getFocusableElements(container) {
    if (!container) return [];
    const nodes = container.querySelectorAll(FOCUSABLE_SELECTOR);
    const result = [];
    for (let i = 0; i < nodes.length; i++) {
      if (isElementFocusable(nodes[i])) result.push(nodes[i]);
    }
    return result;
  }

  function resolveElement(ref) {
    if (!ref) return null;
    if (typeof ref === 'function') {
      try { return resolveElement(ref()); } catch (_) { return null; }
    }
    if (typeof ref === 'string') return document.querySelector(ref);
    if (ref.nodeType === 1) return ref;
    return null;
  }

  function resolveCandidates(ref) {
    if (!ref) return [];
    if (Array.isArray(ref)) {
      const out = [];
      for (let i = 0; i < ref.length; i++) {
        const el = resolveElement(ref[i]);
        if (el) out.push(el);
      }
      return out;
    }
    const single = resolveElement(ref);
    return single ? [single] : [];
  }

  function focusElement(el, preventScroll) {
    if (!el || typeof el.focus !== 'function') return false;
    try {
      if (preventScroll) el.focus({ preventScroll: true });
      else el.focus();
    } catch (_) {
      try { el.focus(); } catch (__) { return false; }
    }
    return document.activeElement === el;
  }

  function focusModalInitial(modalEl, initialFocusRef) {
    const explicit = resolveElement(initialFocusRef);
    if (explicit && modalEl.contains(explicit) && isElementFocusable(explicit)) {
      focusElement(explicit, false);
      return;
    }
    const focusables = getFocusableElements(modalEl);
    if (focusables.length > 0) {
      focusElement(focusables[0], false);
      return;
    }
    if (!modalEl.hasAttribute('tabindex')) {
      modalEl.setAttribute('tabindex', '-1');
    }
    focusElement(modalEl, false);
  }

  function captureTrigger(modalEl, opts) {
    if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
      const explicit = resolveElement(opts.trigger);
      if (explicit && !modalEl.contains(explicit)) return explicit;
      return null;
    }
    const ae = document.activeElement;
    if (ae && ae.nodeType === 1 && ae !== document.body && ae !== document.documentElement && !modalEl.contains(ae)) {
      return ae;
    }
    return null;
  }

  function restoreTriggerFocus(entry) {
    const candidates = [];
    if (entry.trigger) candidates.push(entry.trigger);
    const fallbacks = resolveCandidates(entry.fallbackTrigger);
    for (let i = 0; i < fallbacks.length; i++) {
      candidates.push(fallbacks[i]);
    }
    for (let i = 0; i < candidates.length; i++) {
      const el = candidates[i];
      if (isElementFocusable(el)) {
        el.setAttribute('data-tip-suppressed', '1');
        const clearSuppressed = () => {
          el.removeAttribute('data-tip-suppressed');
          el.removeEventListener('blur', clearSuppressed);
          el.removeEventListener('pointerenter', clearSuppressed);
        };
        el.addEventListener('blur', clearSuppressed);
        el.addEventListener('pointerenter', clearSuppressed);
        if (focusElement(el, true)) {
          return true;
        }
        clearSuppressed();
      }
    }
    return false;
  }

  function findIndex(modalEl) {
    for (let i = stack.length - 1; i >= 0; i--) {
      if (stack[i].el === modalEl) return i;
    }
    return -1;
  }

  function open(modalEl, opts = {}) {
    if (!modalEl) return false;
    const existingIdx = findIndex(modalEl);
    let entry;
    if (existingIdx >= 0) {
      entry = stack.splice(existingIdx, 1)[0];
      if (opts.fallbackTrigger !== undefined) entry.fallbackTrigger = opts.fallbackTrigger;
      if (opts.initialFocus !== undefined) entry.initialFocus = opts.initialFocus;
      if (typeof opts.onClose === 'function') entry.onClose = opts.onClose;
    } else {
      entry = {
        el: modalEl,
        trigger: captureTrigger(modalEl, opts),
        fallbackTrigger: opts.fallbackTrigger || null,
        initialFocus: opts.initialFocus || null,
        onClose: typeof opts.onClose === 'function' ? opts.onClose : null,
      };
    }
    modalEl.classList.add('open');
    stack.push(entry);
    syncInertState();
    if (existingIdx < 0 || !modalEl.contains(document.activeElement) || opts.initialFocus) {
      focusModalInitial(modalEl, entry.initialFocus);
    }
    return true;
  }

  function close(modalEl, opts = {}) {
    if (!modalEl) return false;
    const idx = findIndex(modalEl);
    if (idx < 0) {
      modalEl.classList.remove('open');
      setLayerInert(modalEl, false);
      return false;
    }
    const wasTopmost = idx === stack.length - 1;
    const entry = stack.splice(idx, 1)[0];
    modalEl.classList.remove('open');
    setLayerInert(modalEl, false);
    syncInertState();
    if (wasTopmost && opts.restoreFocus !== false) {
      restoreTriggerFocus(entry);
    }
    return true;
  }

  function closeTop(opts = {}) {
    if (stack.length === 0) return false;
    const top = stack[stack.length - 1];
    if (typeof top.onClose === 'function') {
      top.onClose(opts);
      if (findIndex(top.el) >= 0) {
        close(top.el, opts);
      }
      return true;
    }
    return close(top.el, opts);
  }

  function closeAll(opts = {}) {
    const exceptEl = opts && opts.except ? opts.except : null;
    let guard = stack.length + 4;
    while (stack.length > 0 && guard-- > 0) {
      const top = stack[stack.length - 1];
      if (exceptEl && top.el === exceptEl) {
        if (stack.length === 1) break;
        const lower = stack[stack.length - 2];
        close(lower.el, { restoreFocus: false });
        continue;
      }
      closeTop(opts);
    }
  }

  function isOpen(modalEl) {
    return findIndex(modalEl) >= 0;
  }

  function isTopmost(modalEl) {
    return stack.length > 0 && stack[stack.length - 1].el === modalEl;
  }

  function hasOpenModal() {
    return stack.length > 0;
  }

  function getTop() {
    return stack.length > 0 ? stack[stack.length - 1].el : null;
  }

  window.addEventListener('keydown', (e) => {
    if (stack.length === 0) return;
    const top = stack[stack.length - 1];
    if (!top || !top.el || !top.el.classList.contains('open')) return;

    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopImmediatePropagation();
      closeTop();
      return;
    }

    if (e.key === 'Tab') {
      const focusables = getFocusableElements(top.el);
      if (focusables.length === 0) {
        e.preventDefault();
        if (!top.el.hasAttribute('tabindex')) top.el.setAttribute('tabindex', '-1');
        focusElement(top.el, false);
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const ae = document.activeElement;
      const inside = top.el.contains(ae);
      if (e.shiftKey) {
        if (!inside || ae === first || ae === top.el) {
          e.preventDefault();
          focusElement(last, false);
        }
      } else {
        if (!inside || ae === last) {
          e.preventDefault();
          focusElement(first, false);
        }
      }
    }
  }, true);

  window.__XPROBE_MODAL_MANAGER__ = {
    open,
    close,
    closeTop,
    closeAll,
    isOpen,
    isTopmost,
    hasOpenModal,
    getTop,
    getFocusableElements,
  };
})();

function initAccessibleTablist(tablistEl, options) {
  const opts = options || {};
  if (!tablistEl) {
    return { activate: () => false, activateByIndex: () => false, getTabs: () => [] };
  }
  const getTabs = () => Array.from(tablistEl.querySelectorAll('[role="tab"]'));
  const getKey = typeof opts.getKey === 'function'
    ? opts.getKey
    : (tab) => tab.getAttribute('aria-controls') || tab.id || '';
  const getPanel = typeof opts.getPanel === 'function'
    ? opts.getPanel
    : (tab) => {
        const ctrlId = tab.getAttribute('aria-controls');
        return ctrlId ? document.getElementById(ctrlId) : null;
      };
  const onActivate = typeof opts.onActivate === 'function' ? opts.onActivate : null;

  function updateScrollHints() {
    const maxScroll = Math.max(0, tablistEl.scrollWidth - tablistEl.clientWidth);
    const hasOverflow = maxScroll > 1;
    tablistEl.classList.toggle('is-scroll-left', hasOverflow && tablistEl.scrollLeft > 1);
    tablistEl.classList.toggle('is-scroll-right', hasOverflow && tablistEl.scrollLeft < maxScroll - 1);
  }
  tablistEl.addEventListener('scroll', updateScrollHints, { passive: true });
  tablistEl.addEventListener('wheel', (e) => {
    const maxScroll = tablistEl.scrollWidth - tablistEl.clientWidth;
    if (maxScroll <= 1) return;
    if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
      tablistEl.scrollLeft += e.deltaY;
      e.preventDefault();
    }
  }, { passive: false });
  if (typeof ResizeObserver === 'function') {
    const ro = new ResizeObserver(updateScrollHints);
    ro.observe(tablistEl);
  }
  window.addEventListener('resize', updateScrollHints);
  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(updateScrollHints);
  } else {
    updateScrollHints();
  }

  function activateTabEl(targetTab, moveFocus) {
    const tabs = getTabs();
    if (!tabs.length || !targetTab || !tabs.includes(targetTab)) return false;
    const targetIdx = tabs.indexOf(targetTab);
    tabs.forEach((tab) => {
      const isActive = tab === targetTab;
      tab.classList.toggle('active', isActive);
      tab.setAttribute('aria-selected', String(isActive));
      tab.setAttribute('tabindex', isActive ? '0' : '-1');
      const panelEl = getPanel(tab);
      if (panelEl) panelEl.classList.toggle('active', isActive);
    });
    if (typeof targetTab.scrollIntoView === 'function') {
      targetTab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    }
    updateScrollHints();
    if (moveFocus && typeof targetTab.focus === 'function') {
      targetTab.focus();
    }
    if (onActivate) {
      onActivate(getKey(targetTab), targetIdx, targetTab);
    }
    return true;
  }

  function activate(key, moveFocus) {
    const tabs = getTabs();
    const targetStr = String(key);
    const targetTab = tabs.find((tab) => String(getKey(tab)) === targetStr);
    return activateTabEl(targetTab, Boolean(moveFocus));
  }

  function activateByIndex(idx, moveFocus) {
    const tabs = getTabs();
    if (!tabs.length) return false;
    const count = tabs.length;
    const normIdx = ((idx % count) + count) % count;
    return activateTabEl(tabs[normIdx], Boolean(moveFocus));
  }

  tablistEl.addEventListener('click', (e) => {
    const tab = e.target && e.target.closest ? e.target.closest('[role="tab"]') : null;
    if (!tab || !tablistEl.contains(tab)) return;
    activateTabEl(tab, false);
  });

  tablistEl.addEventListener('keydown', (e) => {
    const tab = e.target && e.target.closest ? e.target.closest('[role="tab"]') : null;
    if (!tab || !tablistEl.contains(tab)) return;
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    const tabs = getTabs().filter((t) => !t.disabled && !t.hidden);
    const currentIdx = tabs.indexOf(tab);
    if (currentIdx < 0) return;

    let nextIdx = -1;
    if (e.key === 'ArrowRight') {
      nextIdx = (currentIdx + 1) % tabs.length;
    } else if (e.key === 'ArrowLeft') {
      nextIdx = (currentIdx - 1 + tabs.length) % tabs.length;
    } else if (e.key === 'Home') {
      nextIdx = 0;
    } else if (e.key === 'End') {
      nextIdx = tabs.length - 1;
    } else {
      return;
    }

    e.preventDefault();
    e.stopPropagation();
    activateTabEl(tabs[nextIdx], true);
  });

  return { activate, activateByIndex, getTabs };
}
window.initAccessibleTablist = initAccessibleTablist;

(function initXprobeLiveAnnouncer() {
  if (typeof window.announceStatus === 'function') return;

  const channelState = {
    polite: { id: 'xprobe-live-polite', commitTimer: null },
    assertive: { id: 'xprobe-live-assertive', commitTimer: null },
  };
  const keyState = new Map();

  function commitAnnouncement(politeness, text) {
    const ch = channelState[politeness] || channelState.polite;
    const el = document.getElementById(ch.id);
    if (!el) return false;
    if (ch.commitTimer) {
      clearTimeout(ch.commitTimer);
      ch.commitTimer = null;
    }
    if (el.textContent === text) {
      el.textContent = '';
      ch.commitTimer = setTimeout(() => {
        ch.commitTimer = null;
        const target = document.getElementById(ch.id);
        if (target) target.textContent = text;
      }, 30);
    } else {
      el.textContent = text;
    }
    return true;
  }

  function announceStatus(message, options) {
    const opts = options || {};
    const text = String(message ?? '').replace(/\s+/g, ' ').trim();
    if (!text) return false;

    const politeness = opts.politeness === 'assertive' ? 'assertive' : 'polite';
    const dedupeKey = opts.dedupeKey ? `${politeness}:${opts.dedupeKey}` : '';
    const minIntervalMs = Number(opts.minIntervalMs) > 0 ? Number(opts.minIntervalMs) : 0;
    const debounce = Boolean(opts.debounce);
    const skipIfSame = Boolean(opts.skipIfSame);

    if (!dedupeKey) {
      return commitAnnouncement(politeness, text);
    }

    let entry = keyState.get(dedupeKey);
    if (!entry) {
      entry = { lastAt: 0, lastText: '', timer: null };
      keyState.set(dedupeKey, entry);
    }

    if (skipIfSame && entry.lastText === text) {
      return false;
    }

    const now = Date.now();
    if (entry.timer) {
      clearTimeout(entry.timer);
      entry.timer = null;
    }

    if (minIntervalMs > 0) {
      const elapsed = now - entry.lastAt;
      if (debounce || elapsed < minIntervalMs) {
        const delay = debounce ? minIntervalMs : Math.max(16, minIntervalMs - elapsed);
        entry.timer = setTimeout(() => {
          entry.timer = null;
          if (skipIfSame && entry.lastText === text) return;
          entry.lastAt = Date.now();
          entry.lastText = text;
          commitAnnouncement(politeness, text);
        }, delay);
        return true;
      }
    }

    entry.lastAt = now;
    entry.lastText = text;
    return commitAnnouncement(politeness, text);
  }

  window.announceStatus = announceStatus;
})();

(function initCrossProbe() {
  const panel = document.getElementById('panel-cross-probe');
  if (!panel) return;

  const escHtml = (typeof window.escHtml === 'function')
    ? window.escHtml
    : (s => String(s ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;'));

  function safeHref(url) {
    const s = String(url ?? '').trim();
    if (!s || /^\/\//.test(s)) return null;
    if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(s)) {
      return /^https?:/i.test(s) ? s : null;
    }
    return s;
  }

  function ownGet(obj, key) {
    if (!obj || typeof obj !== 'object') return undefined;
    return Object.prototype.hasOwnProperty.call(obj, key) ? obj[key] : undefined;
  }

  // DOM refs
  const schCanvas = document.getElementById('cp-sch-canvas');
  const schCtx = schCanvas.getContext('2d', { alpha: false });
  const schVp = document.getElementById('cp-sch-viewport');
  const schTip = document.getElementById('cp-sch-tooltip');
  const schSidebar = document.getElementById('cp-sch-sidebar');
  const schPropsType = document.getElementById('cp-sch-props-type');
  const schProps = document.getElementById('cp-sch-props');
  const schHierSec = document.getElementById('cp-sch-hier-sec');
  const schHierToggle = document.getElementById('cp-sch-hier-toggle');
  const schHierarchy = document.getElementById('cp-sch-hierarchy');
  if (schPropsType && schProps) {
    schPropsType.addEventListener('click', () => {
      const isOpen = schPropsType.classList.toggle('open');
      schPropsType.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      schProps.hidden = !isOpen;
    });
  }
  if (schHierSec && schHierToggle && schHierarchy) {
    schHierToggle.addEventListener('click', () => {
      const isOpen = schHierSec.classList.toggle('open');
      schHierToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      schHierarchy.hidden = !isOpen;
    });
  }
  const schFooter = document.getElementById('cp-sch-footer');
  const schPanelToggle = document.getElementById('cp-sch-panel-toggle');
  const schPageLbl = document.getElementById('cp-sch-page-lbl');
  const schPrevPageBtn = document.getElementById('cp-sch-prev-page');
  const schNextPageBtn = document.getElementById('cp-sch-next-page');
  const pcbPrevLayerBtn = document.getElementById('cp-pcb-prev-layer');
  const pcbNextLayerBtn = document.getElementById('cp-pcb-next-layer');

  const pcbCanvas = document.getElementById('cp-pcb-canvas');
  const pcbCtx = pcbCanvas.getContext('2d', { alpha: false });
  const pcbVp = document.getElementById('cp-pcb-viewport');
  const view3dVp = document.getElementById('cp-3d-viewport');
  const pcbTip = document.getElementById('cp-pcb-tooltip');
  const layerSwatch = document.getElementById('cp-layer-swatch');
  const activeLayerLbl = document.getElementById('cp-active-layer-lbl');
  const pcbSidebar = document.getElementById('cp-pcb-sidebar');
  const pcbPanelToggle = document.getElementById('cp-pcb-panel-toggle');
  const pcbPropsType = document.getElementById('cp-pcb-props-type');
  const pcbProps = document.getElementById('cp-pcb-props');
  const arPropsType = document.getElementById('cp-ar-props-type');
  const arProps = document.getElementById('cp-ar-props');
  const kcLayersList = document.getElementById('cp-kc-layers-list');
  const kcObjectsList = document.getElementById('cp-kc-objects-list');
  const kcCompFilter = document.getElementById('cp-pcb-comp-filter');
  const kcCompList = document.getElementById('cp-pcb-comp-list');
  const kcNetsList = document.getElementById('cp-kc-nets-list');
  const kcNetClasses = document.getElementById('cp-kc-netclasses');
  const netFilterInput = document.getElementById('cp-net-filter');
  const arCompList = document.getElementById('cp-ar-comp-list');
  const arCompFilter = document.getElementById('cp-ar-comp-filter');
  const arNetsList = document.getElementById('cp-ar-nets-list');
  const arNetFilterInput = document.getElementById('cp-ar-net-filter');
  const presetsSel = document.getElementById('cp-pcb-presets');
  const viewportsSel = document.getElementById('cp-pcb-viewports');
  const flipBoardChk = document.getElementById('cp-flip-board');
  const pcbHint = document.getElementById('cp-pcb-hint');
  const pcbFooter = document.getElementById('cp-pcb-footer');

  let CP_DATA = null;
  let initialized = false;
  let pendingPageNum = null;
  let pendingFocusSch = false;

  const EYE_OPEN_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/></svg>';
  const EYE_OFF_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M17.94 17.94A10.9 10.9 0 0 1 12 19c-7 0-11-7-11-7a21.8 21.8 0 0 1 5.06-5.94M9.9 4.24A9.1 9.1 0 0 1 12 4c7 0 11 8 11 8a21.8 21.8 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>';

  function syncVisibilityToggle(btn, itemName, isVisible) {
    const visible = Boolean(isVisible);
    btn.className = 'cp-kc-eye' + (visible ? '' : ' off');
    btn.setAttribute('aria-label', `${itemName} visibility`);
    btn.setAttribute('aria-pressed', visible ? 'true' : 'false');
    btn.title = visible ? `Hide ${itemName}` : `Show ${itemName}`;
    btn.innerHTML = visible ? EYE_OPEN_SVG : EYE_OFF_SVG;
  }

  function createVisibilityToggle(itemName, isVisible, onToggle) {
    const btn = document.createElement('button');
    btn.type = 'button';
    syncVisibilityToggle(btn, itemName, isVisible);
    btn.addEventListener('click', e => {
      e.stopPropagation();
      btn.focus({ preventScroll: true });
      const nextVis = onToggle(e);
      if (typeof nextVis === 'boolean') {
        syncVisibilityToggle(btn, itemName, nextVis);
      }
    });
    return btn;
  }

  const state = {
    pageIdx: 0,
    hierExpanded: true,
    activeLayer: '',
    dimMode: 'normal', // 'normal' | 'dim' | 'hide'
    flipBoard: false,
    selection: [], // array of { type: 'comp'|'net', id: string }
    hoverSch: null,
    hoverPcb: null,
    schCam: { x: 0, y: 0, scale: 1 },
    pcbCam: { x: 0, y: 0, scale: 20 },
    imgCache: new Map(),
    activeImg: null,
    layerVis: Object.create(null),
    objects: {
      tracks: true,
      tracksAlpha: 1.0,
      vias: true,
      viasAlpha: 1.0,
      pads: true,
      padsAlpha: 1.0,
      zones: true,
      zonesAlpha: 0.55,
      filledShapes: true,
      filledShapesAlpha: 0.85,
      footprintsFront: true,
      footprintsBack: true,
      values: false,
      references: true,
      netNames: true,
    },
    pcbFilter: {
      all: true, footprints: true, tracks: true, pads: true, vias: true, zones: true,
    },
    schFilter: {
      symbols: true, wires: true,
    },
    hiddenNets: new Set(),
    hiddenClasses: new Set(),
    netColorMode: 'all', // 'all' | 'highlighted' | 'none'
    netLabelMode: 'all', // 'all' | 'selected' | 'none'
    pcbGridMm: 1.0,
    pcbCursor: { x: 0, y: 0 },
  };

  // ── SHARED DISTANCE RULER ENGINE (PCB, 3D, LIVE AR) ────────────────
  const rulerState = {
    pcb: { active: false, p1: null, p2: null, hover: null },
    v3d: { active: false, p1: null, p2: null, hover: null },
    ar:  { active: false, p1: null, p2: null, hover: null, frameKind: 'pcb' },
  };

  function formatRulerMm(val) {
    const abs = Math.abs(val);
    if (!Number.isFinite(abs) || abs < 0.005) return '0';
    return String(Number(abs.toFixed(2)));
  }

  function isDarkCanvasContext(mode) {
    if (mode === 'pcb' || mode === 'ar') return true;
    const theme = document.documentElement.getAttribute('data-theme');
    return theme !== 'light' && theme !== 'papal';
  }

  // Draws the live graduated ruler following the cursor when only p1 is selected:
  // 0 mark at p1, primary marks every 10 mm with labels, secondary marks every 1 mm.
  function drawGraduatedRuler(ctx, w, h, projectAtMm, distMm, deltas, opts) {
    const is3d = Boolean(opts && opts.is3d);
    const pStart = projectAtMm(0);
    const pEnd = projectAtMm(distMm);
    if (!pStart || !pEnd) return;

    const dxPx = pEnd[0] - pStart[0];
    const dyPx = pEnd[1] - pStart[1];
    const lenPx = Math.hypot(dxPx, dyPx);

    ctx.save();

    // Origin marker at p1
    const drawOriginDot = (pt, fill) => {
      ctx.beginPath();
      ctx.arc(pt[0], pt[1], 4.5, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(pt[0], pt[1], 3.2, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
    };

    if (lenPx >= 2 && distMm > 1e-4) {
      const ux = dxPx / lenPx;
      const uy = dyPx / lenPx;
      // Normal pointing to the "top/left" side of the ruler strip (flip if upside down so labels stay upright)
      const flipSide = ux < 0 ? -1 : 1;
      const nx = -uy * flipSide;
      const ny = ux * flipSide;
      const stripW = 24;

      // Ruler translucent body strip
      const extPx = 10;
      const s0x = pStart[0] - ux * 6;
      const s0y = pStart[1] - uy * 6;
      const s1x = pEnd[0] + ux * extPx;
      const s1y = pEnd[1] + uy * extPx;

      ctx.beginPath();
      ctx.moveTo(s0x, s0y);
      ctx.lineTo(s1x, s1y);
      ctx.lineTo(s1x + nx * stripW, s1y + ny * stripW);
      ctx.lineTo(s0x + nx * stripW, s0y + ny * stripW);
      ctx.closePath();
      ctx.fillStyle = 'rgba(255, 252, 240, 0.90)';
      ctx.fill();
      ctx.lineWidth = 1.1;
      ctx.strokeStyle = 'rgba(17, 24, 39, 0.85)';
      ctx.stroke();

      // Baseline measurement edge (p1 -> cursor)
      ctx.beginPath();
      ctx.moveTo(pStart[0], pStart[1]);
      ctx.lineTo(pEnd[0], pEnd[1]);
      ctx.lineWidth = 1.8;
      ctx.strokeStyle = '#111827';
      ctx.stroke();

      // Graduated ticks: 0 mark, primary every 10 mm, mid every 5 mm, secondary every 1 mm
      const pxPerMm = lenPx / distMm;
      const maxMm = Math.min(Math.floor(distMm), 2000);
      const show1mm = pxPerMm >= 1.8;
      const show5mm = pxPerMm >= 0.6;
      const labelStepMm = pxPerMm >= 2.2 ? 10 : (pxPerMm >= 0.8 ? 20 : (pxPerMm >= 0.35 ? 50 : 100));
      const angle = Math.atan2(uy * flipSide, ux * flipSide);

      ctx.font = '600 9.5px "Roboto Mono", ui-monospace, monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      const stepMm = show1mm ? 1 : (show5mm ? 5 : 10);
      for (let mm = 0; mm <= maxMm; mm += stepMm) {
        const tp = projectAtMm(mm);
        if (!tp) continue;
        const isPrimary = (mm % 10 === 0);
        const isMid = !isPrimary && (mm % 5 === 0);
        const tickLen = isPrimary ? 11 : (isMid ? 7.5 : 5);
        ctx.beginPath();
        ctx.moveTo(tp[0], tp[1]);
        ctx.lineTo(tp[0] + nx * tickLen, tp[1] + ny * tickLen);
        ctx.lineWidth = isPrimary ? 1.5 : (isMid ? 1.15 : 0.85);
        ctx.strokeStyle = isPrimary ? '#111827' : 'rgba(17, 24, 39, 0.78)';
        ctx.stroke();

        if (isPrimary && (mm === 0 || mm % labelStepMm === 0)) {
          const lx = tp[0] + nx * 17.5;
          const ly = tp[1] + ny * 17.5;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.rotate(angle);
          ctx.fillStyle = '#111827';
          ctx.fillText(String(mm), 0, 0);
          ctx.restore();
        }
      }
    }

    drawOriginDot(pStart, '#111827');
    drawOriginDot(pEnd, '#2563EB');

    // Live cursor readout pill (Dist, dX, dY, [dZ])
    const rows = [
      { tag: 'Dist:', val: `${formatRulerMm(distMm)}mm`, bg: '#111827' },
      { tag: 'dX:', val: `${formatRulerMm(deltas.dx)}mm`, bg: '#DC2626' },
      { tag: 'dY:', val: `${formatRulerMm(deltas.dy)}mm`, bg: '#15803D' },
    ];
    if (is3d) {
      rows.push({ tag: 'dZ:', val: `${formatRulerMm(deltas.dz)}mm`, bg: '#1D4ED8' });
    }
    ctx.font = '600 11px "Roboto Mono", ui-monospace, monospace';
    const tagW = 38;
    const rowH = 19;
    let maxValW = 46;
    for (const r of rows) {
      maxValW = Math.max(maxValW, Math.ceil(ctx.measureText(r.val).width) + 12);
    }
    const boxW = tagW + maxValW;
    const boxH = rows.length * rowH;
    let bx = pEnd[0] + 18;
    let by = pEnd[1] + 18;
    if (bx + boxW + 8 > w) bx = pEnd[0] - boxW - 18;
    if (by + boxH + 8 > h) by = pEnd[1] - boxH - 18;
    bx = Math.max(8, Math.min(w - boxW - 8, bx));
    by = Math.max(8, Math.min(h - boxH - 8, by));

    ctx.shadowColor = 'rgba(0,0,0,0.28)';
    ctx.shadowBlur = 8;
    ctx.shadowOffsetY = 2;
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(bx, by, boxW, boxH);
    ctx.shadowBlur = 0;
    ctx.shadowOffsetY = 0;

    rows.forEach((r, idx) => {
      const ry = by + idx * rowH;
      ctx.fillStyle = r.bg;
      ctx.fillRect(bx, ry, tagW, rowH);
      ctx.fillStyle = '#FFFFFF';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(r.tag, bx + 4, ry + rowH * 0.5 + 0.5);

      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(bx + tagW, ry, maxValW, rowH);
      ctx.fillStyle = '#111827';
      ctx.fillText(r.val, bx + tagW + 6, ry + rowH * 0.5 + 0.5);

      if (idx > 0) {
        ctx.beginPath();
        ctx.moveTo(bx, ry);
        ctx.lineTo(bx + boxW, ry);
        ctx.lineWidth = 0.75;
        ctx.strokeStyle = '#D1D5DB';
        ctx.stroke();
      }
    });
    ctx.lineWidth = 1;
    ctx.strokeStyle = '#374151';
    ctx.strokeRect(bx + 0.5, by + 0.5, boxW - 1, boxH - 1);

    ctx.restore();
  }

  // Draws the SolidWorks-style completed measurement representation:
  // true distance line, red dX / green dY / blue dZ component segments,
  // midpoint circle nodes, leader lines, and colored-badge + white-value callouts.
  function drawSolidWorksMeasurement(ctx, w, h, opts) {
    const { sP1, sP2, segments, distMm, darkBg } = opts;
    if (!sP1 || !sP2) return;

    ctx.save();

    const drawCasedLine = (a, b, color, width) => {
      if (!a || !b) return;
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.lineCap = 'round';
      ctx.lineWidth = width + 2.2;
      ctx.strokeStyle = darkBg ? 'rgba(0, 0, 0, 0.58)' : 'rgba(255, 255, 255, 0.75)';
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.lineWidth = width;
      ctx.strokeStyle = color;
      ctx.stroke();
    };

    // 1. Draw orthogonal dX, dY, [dZ] component lines
    for (const seg of segments) {
      if (seg.a && seg.b && Math.hypot(seg.b[0] - seg.a[0], seg.b[1] - seg.a[1]) > 0.5) {
        drawCasedLine(seg.a, seg.b, seg.lineColor, 2.2);
      }
    }

    // 2. Draw true distance line (p1 -> p2)
    const distLineColor = darkBg ? '#F8FAFC' : '#111827';
    drawCasedLine(sP1, sP2, distLineColor, 2.0);

    // 3. Draw endpoint dots (SolidWorks black dots with crisp contrast halo)
    for (const ep of [sP1, sP2]) {
      ctx.beginPath();
      ctx.arc(ep[0], ep[1], 4.8, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(ep[0], ep[1], 3.4, 0, Math.PI * 2);
      ctx.fillStyle = '#111827';
      ctx.fill();
    }

    // 4. Prepare callouts: Dist + each axis component
    const distMid = [(sP1[0] + sP2[0]) * 0.5, (sP1[1] + sP2[1]) * 0.5];
    const allPts = [sP1, sP2];
    for (const seg of segments) {
      if (seg.a) allPts.push(seg.a);
      if (seg.b) allPts.push(seg.b);
    }
    let cx = 0, cy = 0;
    for (const p of allPts) { cx += p[0]; cy += p[1]; }
    cx /= allPts.length;
    cy /= allPts.length;

    ctx.font = '600 11.5px "Roboto Mono", ui-monospace, monospace';
    const boxH = 22;
    const calloutItems = [
      {
        tag: 'Dist:',
        val: `${formatRulerMm(distMm)}mm`,
        bg: '#111827',
        mid: distMid,
        dirHint: [1, -0.35],
      },
      ...segments.map((seg, i) => ({
        tag: seg.tag,
        val: `${formatRulerMm(seg.valMm)}mm`,
        bg: seg.badgeBg,
        mid: seg.mid || distMid,
        dirHint: i === 0 ? [0.2, 1] : (i === 1 ? [-1, 0.2] : [0.5, -1]),
      })),
    ];

    const boxes = calloutItems.map((item) => {
      const tagW = Math.ceil(ctx.measureText(item.tag).width) + 10;
      const valW = Math.ceil(ctx.measureText(item.val).width) + 12;
      const bw = tagW + valW;
      let vx = item.mid[0] - cx;
      let vy = item.mid[1] - cy;
      let vlen = Math.hypot(vx, vy);
      if (vlen < 6) {
        vx = item.dirHint[0];
        vy = item.dirHint[1];
        vlen = Math.hypot(vx, vy) || 1;
      }
      const offDist = 48;
      const px = item.mid[0] + (vx / vlen) * offDist - bw * 0.5;
      const py = item.mid[1] + (vy / vlen) * offDist - boxH * 0.5;
      return {
        ...item,
        tagW,
        valW,
        bw,
        bh: boxH,
        x: Math.max(8, Math.min(w - bw - 8, px)),
        y: Math.max(8, Math.min(h - boxH - 8, py)),
      };
    });

    // Pairwise collision avoidance so callout boxes never overlap
    const pad = 6;
    for (let iter = 0; iter < 10; iter++) {
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          const ox = Math.min(a.x + a.bw + pad, b.x + b.bw + pad) - Math.max(a.x, b.x);
          const oy = Math.min(a.y + a.bh + pad, b.y + b.bh + pad) - Math.max(a.y, b.y);
          if (ox > 0 && oy > 0) {
            if (oy <= ox) {
              const dy = (a.y + a.bh * 0.5 <= b.y + b.bh * 0.5) ? -oy * 0.52 : oy * 0.52;
              a.y += dy;
              b.y -= dy;
            } else {
              const dx = (a.x + a.bw * 0.5 <= b.x + b.bw * 0.5) ? -ox * 0.52 : ox * 0.52;
              a.x += dx;
              b.x -= dx;
            }
            a.x = Math.max(8, Math.min(w - a.bw - 8, a.x));
            a.y = Math.max(8, Math.min(h - a.bh - 8, a.y));
            b.x = Math.max(8, Math.min(w - b.bw - 8, b.x));
            b.y = Math.max(8, Math.min(h - b.bh - 8, b.y));
          }
        }
      }
    }

    // 5. Draw leader lines + midpoint circle dots + SolidWorks callout boxes
    for (const b of boxes) {
      const attachRight = (b.mid[0] > b.x + b.bw * 0.5);
      const ax = attachRight ? (b.x + b.bw) : b.x;
      const ay = b.y + b.bh * 0.5;

      // Leader line with contrast halo
      ctx.beginPath();
      ctx.moveTo(b.mid[0], b.mid[1]);
      ctx.lineTo(ax, ay);
      ctx.lineWidth = 2.6;
      ctx.strokeStyle = darkBg ? 'rgba(0, 0, 0, 0.55)' : 'rgba(255, 255, 255, 0.8)';
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(b.mid[0], b.mid[1]);
      ctx.lineTo(ax, ay);
      ctx.lineWidth = 1.15;
      ctx.strokeStyle = darkBg ? '#E2E8F0' : '#1F2937';
      ctx.stroke();

      // Segment midpoint circle node
      ctx.beginPath();
      ctx.arc(b.mid[0], b.mid[1], 3.1, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.lineWidth = 1.3;
      ctx.strokeStyle = '#111827';
      ctx.stroke();

      // Callout box shadow
      ctx.shadowColor = 'rgba(0, 0, 0, 0.25)';
      ctx.shadowBlur = 6;
      ctx.shadowOffsetY = 2;
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(b.x, b.y, b.bw, b.bh);
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      // Colored left tag
      ctx.fillStyle = b.bg;
      ctx.fillRect(b.x, b.y, b.tagW, b.bh);
      ctx.fillStyle = '#FFFFFF';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(b.tag, b.x + 5, b.y + b.bh * 0.5 + 0.5);

      // White right value box
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(b.x + b.tagW, b.y, b.valW, b.bh);
      ctx.fillStyle = '#111827';
      ctx.fillText(b.val, b.x + b.tagW + 6, b.y + b.bh * 0.5 + 0.5);

      // Crisp border
      ctx.lineWidth = 1;
      ctx.strokeStyle = '#374151';
      ctx.strokeRect(b.x + 0.5, b.y + 0.5, b.bw - 1, b.bh - 1);

      // Leader attachment dot on callout edge
      ctx.beginPath();
      ctx.arc(ax, ay, 2.3, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.lineWidth = 1;
      ctx.strokeStyle = '#111827';
      ctx.stroke();
    }

    ctx.restore();
  }

  function renderPcbRulerOverlay(ctx, w, h) {
    const r = rulerState.pcb;
    if (!r.active || !r.p1) return;
    if (r.p2) {
      const sP1 = pcbToScreen(r.p1.x, r.p1.y);
      const sP2 = pcbToScreen(r.p2.x, r.p2.y);
      const sCorner = pcbToScreen(r.p2.x, r.p1.y);
      const dx = r.p2.x - r.p1.x;
      const dy = r.p2.y - r.p1.y;
      const dist = Math.hypot(dx, dy);
      drawSolidWorksMeasurement(ctx, w, h, {
        sP1,
        sP2,
        distMm: dist,
        darkBg: true,
        segments: [
          {
            tag: 'dX:',
            valMm: dx,
            lineColor: '#EF4444',
            badgeBg: '#DC2626',
            a: sP1,
            b: sCorner,
            mid: [(sP1[0] + sCorner[0]) * 0.5, (sP1[1] + sCorner[1]) * 0.5],
          },
          {
            tag: 'dY:',
            valMm: dy,
            lineColor: '#22C55E',
            badgeBg: '#15803D',
            a: sCorner,
            b: sP2,
            mid: [(sCorner[0] + sP2[0]) * 0.5, (sCorner[1] + sP2[1]) * 0.5],
          },
        ],
      });
    } else if (r.hover) {
      const dx = r.hover.x - r.p1.x;
      const dy = r.hover.y - r.p1.y;
      const dist = Math.hypot(dx, dy);
      const ux = dist > 1e-6 ? dx / dist : 1;
      const uy = dist > 1e-6 ? dy / dist : 0;
      drawGraduatedRuler(
        ctx,
        w,
        h,
        (mm) => pcbToScreen(r.p1.x + ux * mm, r.p1.y + uy * mm),
        dist,
        { dx, dy, dz: 0 },
        { is3d: false }
      );
    } else {
      const sP1 = pcbToScreen(r.p1.x, r.p1.y);
      ctx.save();
      ctx.beginPath();
      ctx.arc(sP1[0], sP1[1], 4.5, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(sP1[0], sP1[1], 3.2, 0, Math.PI * 2);
      ctx.fillStyle = '#111827';
      ctx.fill();
      ctx.restore();
    }
  }

  function syncRulerButtons() {
    const isMac = /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent);
    const hk = isMac ? '⌘⇧M' : 'Ctrl+⇧+M';
    const map = [
      ['cp-pcb-ruler', rulerState.pcb.active],
      ['cp-3d-ruler', rulerState.v3d.active],
      ['cp-ar-ruler', rulerState.ar.active],
    ];
    for (const [id, active] of map) {
      const btn = document.getElementById(id);
      if (!btn) continue;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.title = active ? `Deactivate ruler (${hk})` : `Measure distance (${hk})`;
    }
    if (pcbVp) {
      pcbVp.style.cursor = rulerState.pcb.active ? 'crosshair' : (state.hoverPcb ? 'pointer' : 'grab');
    }
    if (typeof view3dVp !== 'undefined' && view3dVp) {
      view3dVp.style.cursor = rulerState.v3d.active ? 'crosshair' : ((v3d.hoverRef || v3d.hoverPcbHit) ? 'pointer' : 'grab');
    }
    if (typeof arCanvas !== 'undefined' && arCanvas) {
      if (rulerState.ar.active) arCanvas.style.cursor = 'crosshair';
      else if (typeof arState !== 'undefined' && !arState.alignWizard) arCanvas.style.cursor = arState.running ? 'grab' : '';
    }
  }

  function setRulerActive(mode, active) {
    const key = mode === '3d' ? 'v3d' : mode;
    const r = rulerState[key];
    if (!r) return;
    r.active = Boolean(active);
    if (!r.active) {
      r.p1 = null;
      r.p2 = null;
      r.hover = null;
    }
    if (key === 'pcb' && r.active && pcbTip) pcbTip.style.display = 'none';
    if (key === 'v3d' && r.active && typeof view3dTip !== 'undefined' && view3dTip) view3dTip.style.display = 'none';
    if (key === 'ar' && r.active && typeof arHideTooltip === 'function') arHideTooltip();
    syncRulerButtons();
    if (key === 'pcb') scheduleRenderPcb();
    else if (key === 'v3d' && typeof request3dRender === 'function') {
      if (typeof render3dRulerOverlay === 'function') render3dRulerOverlay();
      request3dRender();
    }
  }

  function toggleRuler(mode) {
    const key = mode === '3d' ? 'v3d' : mode;
    const r = rulerState[key];
    if (!r) return;
    setRulerActive(mode, !r.active);
  }

  const VIRTUAL_LAYERS = [
    { name: 'Edge.Cuts', label: 'Edge.Cuts (Board Outline)', color: '#EAB308', group: 'virtual', side: 'both' },
    { name: 'F.Courtyard', label: 'F.Courtyard (Top Components)', color: '#EC4899', group: 'virtual', side: 'top' },
    { name: 'B.Courtyard', label: 'B.Courtyard (Bottom Components)', color: '#06B6D4', group: 'virtual', side: 'bot' },
  ];

  let compByRef = Object.create(null);
  let netNameToIdx = Object.create(null);
  let layerByName = Object.create(null);
  let virtualByName = Object.create(null);

  // ── THEME COLOR CACHE, RAF SCHEDULER & SPATIAL INDICES ─────────────
  let cachedSurfaceBg = '#F4E9DC';
  let cachedWatermarkColors = { c1: '#38bdf8', c2: '#c084fc', c3: '#fb923c', tick: '#525660', ink: '#E3E3E3' };
  function refreshThemeColorCache() {
    const cs = getComputedStyle(document.documentElement);
    cachedSurfaceBg = cs.getPropertyValue('--surface-variant').trim() || '#F4E9DC';
    cachedWatermarkColors = {
      c1: cs.getPropertyValue('--xp-c1').trim() || '#38bdf8',
      c2: cs.getPropertyValue('--xp-c2').trim() || '#c084fc',
      c3: cs.getPropertyValue('--xp-c3').trim() || '#fb923c',
      tick: cs.getPropertyValue('--xp-tick').trim() || '#525660',
      ink: cs.getPropertyValue('--gem-ink').trim() || '#E3E3E3',
    };
  }
  refreshThemeColorCache();
  new MutationObserver(refreshThemeColorCache).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-theme'],
  });

  let schVpRect = { left: 0, top: 0, width: 0, height: 0 };
  let pcbVpRect = { left: 0, top: 0, width: 0, height: 0 };
  let view3dVpRect = { left: 0, top: 0, width: 0, height: 0 };
  function refresh3dVpRect() {
    if (!view3dVp) return view3dVpRect;
    const vr = view3dVp.getBoundingClientRect();
    view3dVpRect = { left: vr.left, top: vr.top, width: vr.width, height: vr.height };
    return view3dVpRect;
  }
  function getCached3dRect() {
    if (view3dVpRect && view3dVpRect.width > 0 && view3dVpRect.height > 0) return view3dVpRect;
    return refresh3dVpRect();
  }
  function refreshVpRects() {
    const sr = schVp.getBoundingClientRect();
    schVpRect = { left: sr.left, top: sr.top, width: sr.width, height: sr.height };
    const pr = pcbVp.getBoundingClientRect();
    pcbVpRect = { left: pr.left, top: pr.top, width: pr.width, height: pr.height };
    refresh3dVpRect();
  }

  let footerRafId = 0;
  let lastSchFooterHtml = '';
  let lastPcbFooterHtml = '';
  function scheduleFooterUpdate() {
    if (!footerRafId) {
      footerRafId = requestAnimationFrame(() => {
        footerRafId = 0;
        updateFooters();
      });
    }
  }

  let schRafId = 0;
  let pcbRafId = 0;
  let pcbInteracting = false;
  let pcbSettleTimer = 0;
  function markPcbInteracting() {
    pcbInteracting = true;
    if (typeof abortHiResJob === 'function') abortHiResJob();
    if (pcbSettleTimer) clearTimeout(pcbSettleTimer);
    pcbSettleTimer = setTimeout(() => {
      pcbInteracting = false;
      pcbSettleTimer = 0;
      scheduleRenderPcb();
    }, 120);
  }
  function scheduleRenderSch() {
    if (!schRafId) {
      schRafId = requestAnimationFrame(() => {
        schRafId = 0;
        renderSchematic();
      });
    }
  }
  function scheduleRenderPcb(opts) {
    if (opts && opts.interacting) markPcbInteracting();
    if (!pcbRafId) {
      pcbRafId = requestAnimationFrame(() => {
        pcbRafId = 0;
        renderPcb();
      });
    }
  }
  function scheduleRenderAll() {
    scheduleRenderSch();
    scheduleRenderPcb();
  }

  const PCB_GRID_N = 64;
  const PCB_GRID_CELLS = PCB_GRID_N * PCB_GRID_N;
  let netClassArr = [];
  let netVisMask = new Uint8Array(0);
  let netVisVersion = 0;
  let pcbGridMeta = { xmin: 0, ymin: 0, xmax: 10, ymax: 10, invW: 1, invH: 1 };
  let compGrid = null;
  let largeComps = [];
  let compStamp = new Uint32Array(0);
  let compStampId = 1;

  function rebuildNetVisMask() {
    const nets = CP_DATA?.pcb?.nets || [];
    if (netVisMask.length !== nets.length) {
      netVisMask = new Uint8Array(nets.length);
    }
    for (let i = 0; i < nets.length; i++) {
      const name = nets[i];
      if (i === 0 || !name || name === '$NONE$') {
        netVisMask[i] = 1;
      } else if (state.hiddenNets.has(name) || state.hiddenClasses.has(netClassArr[i])) {
        netVisMask[i] = 0;
      } else {
        netVisMask[i] = 1;
      }
    }
    netVisVersion++;
  }

  function isNetVisibleFast(nidx) {
    if (!nidx || nidx <= 0 || nidx >= netVisMask.length) return true;
    return netVisMask[nidx] === 1;
  }

  function getCellRange(x0, y0, x1, y1) {
    const m = pcbGridMeta;
    let cx0 = Math.floor((x0 - m.xmin) * m.invW);
    let cy0 = Math.floor((y0 - m.ymin) * m.invH);
    let cx1 = Math.floor((x1 - m.xmin) * m.invW);
    let cy1 = Math.floor((y1 - m.ymin) * m.invH);
    if (cx0 < 0) cx0 = 0; else if (cx0 >= PCB_GRID_N) cx0 = PCB_GRID_N - 1;
    if (cy0 < 0) cy0 = 0; else if (cy0 >= PCB_GRID_N) cy0 = PCB_GRID_N - 1;
    if (cx1 < 0) cx1 = 0; else if (cx1 >= PCB_GRID_N) cx1 = PCB_GRID_N - 1;
    if (cy1 < 0) cy1 = 0; else if (cy1 >= PCB_GRID_N) cy1 = PCB_GRID_N - 1;
    if (cx1 < cx0) { const t = cx0; cx0 = cx1; cx1 = t; }
    if (cy1 < cy0) { const t = cy0; cy0 = cy1; cy1 = t; }
    return [cx0, cy0, cx1, cy1];
  }

  function gridInsert(grid, largeList, idx, x0, y0, x1, y1, maxSpan) {
    const [cx0, cy0, cx1, cy1] = getCellRange(x0, y0, x1, y1);
    const span = (cx1 - cx0 + 1) * (cy1 - cy0 + 1);
    if (span > maxSpan) {
      largeList.push(idx);
      return;
    }
    for (let cy = cy0; cy <= cy1; cy++) {
      const rowOff = cy * PCB_GRID_N;
      for (let cx = cx0; cx <= cx1; cx++) {
        const key = rowOff + cx;
        let bucket = grid[key];
        if (!bucket) { bucket = []; grid[key] = bucket; }
        bucket.push(idx);
      }
    }
  }

  function buildPcbIndices() {
    if (!CP_DATA?.pcb) return;
    const nets = CP_DATA.pcb.nets || [];
    netClassArr = new Array(nets.length);
    for (let i = 0; i < nets.length; i++) {
      netClassArr[i] = nets[i] ? classifyNet(nets[i]) : 'Default';
    }
    rebuildNetVisMask();

    const bbox = CP_DATA.pcb.bbox || [0, 0, 10, 10];
    const xmin = bbox[0] - 0.5;
    const ymin = bbox[1] - 0.5;
    const xmax = bbox[2] + 0.5;
    const ymax = bbox[3] + 0.5;
    const spanW = Math.max(xmax - xmin, 1e-3);
    const spanH = Math.max(ymax - ymin, 1e-3);
    pcbGridMeta = {
      xmin,
      ymin,
      xmax,
      ymax,
      invW: PCB_GRID_N / spanW,
      invH: PCB_GRID_N / spanH,
    };

    const comps = CP_DATA.pcb.components || [];
    compGrid = new Array(PCB_GRID_CELLS);
    largeComps = [];
    compStamp = new Uint32Array(comps.length);
    compStampId = 1;
    for (let i = 0; i < comps.length; i++) {
      const c = comps[i];
      const [x0, y0, x1, y1] = c.bbox || [c.x - 0.5, c.y - 0.5, c.x + 0.5, c.y + 0.5];
      c._area = Math.max(0, (x1 - x0) * (y1 - y0));
      c._path = null;
      gridInsert(compGrid, largeComps, i, x0, y0, x1, y1, 64);
    }

    const layers = CP_DATA.pcb.layers || [];
    for (const lyr of layers) {
      // Polygons
      const polys = lyr.polys || [];
      lyr._polyGrid = polys.length ? new Array(PCB_GRID_CELLS) : null;
      lyr._largePolys = [];
      lyr._byNetPolys = new Map();
      lyr._polyStamp = polys.length ? new Uint32Array(polys.length) : null;
      lyr._polyStampId = 1;
      lyr._simplePolys = [];
      lyr._voidPolys = [];
      lyr._ovCanvas = null;
      lyr._ovKey = '';
      lyr._ovDone = false;
      lyr._ovCursor = null;
      for (let pi = 0; pi < polys.length; pi++) {
        const poly = polys[pi];
        let px0 = Infinity, py0 = Infinity, px1 = -Infinity, py1 = -Infinity;
        for (const contour of poly.c) {
          const pts = contour.pts;
          if (!pts) continue;
          for (let k = 0; k < pts.length; k++) {
            const x = pts[k][0], y = pts[k][1];
            if (x < px0) px0 = x;
            if (x > px1) px1 = x;
            if (y < py0) py0 = y;
            if (y > py1) py1 = y;
          }
        }
        if (!isFinite(px0)) { px0 = 0; py0 = 0; px1 = 0; py1 = 0; }
        poly._bbox = [px0, py0, px1, py1];
        poly._bw = px1 - px0;
        poly._bh = py1 - py0;
        poly._path = null;
        if (poly.c.length === 1) lyr._simplePolys.push(poly);
        else if (poly.c.length > 1) lyr._voidPolys.push(poly);
        if (poly.n > 0) {
          let arr = lyr._byNetPolys.get(poly.n);
          if (!arr) { arr = []; lyr._byNetPolys.set(poly.n, arr); }
          arr.push(poly);
        }
        gridInsert(lyr._polyGrid, lyr._largePolys, pi, px0, py0, px1, py1, 64);
      }

      // Lines
      const lines = lyr.lines || [];
      lyr._lineGrid = lines.length ? new Array(PCB_GRID_CELLS) : null;
      lyr._largeLines = [];
      lyr._byNetLines = new Map();
      lyr._lineStamp = lines.length ? new Uint32Array(lines.length) : null;
      lyr._lineStampId = 1;
      const bucketMap = new Map();
      let maxLineW = 0;
      for (let li = 0; li < lines.length; li++) {
        const seg = lines[li];
        const w = seg[4];
        if (w > maxLineW) maxLineW = w;
        const nidx = seg[5];
        if (nidx > 0) {
          let arr = lyr._byNetLines.get(nidx);
          if (!arr) { arr = []; lyr._byNetLines.set(nidx, arr); }
          arr.push(seg);
        }
        const bKey = Math.round(w * 200);
        let bObj = bucketMap.get(bKey);
        if (!bObj) { bObj = { w, segs: [] }; bucketMap.set(bKey, bObj); }
        bObj.segs.push(seg);
        const hw = w * 0.5;
        const x0 = seg[0] < seg[2] ? seg[0] : seg[2];
        const x1 = seg[0] > seg[2] ? seg[0] : seg[2];
        const y0 = seg[1] < seg[3] ? seg[1] : seg[3];
        const y1 = seg[1] > seg[3] ? seg[1] : seg[3];
        gridInsert(lyr._lineGrid, lyr._largeLines, li, x0 - hw, y0 - hw, x1 + hw, y1 + hw, 16);
      }
      lyr._lineBuckets = Array.from(bucketMap.values());
      lyr._maxLineHalfW = maxLineW * 0.5;

      // Arcs
      const arcs = lyr.arcs || [];
      lyr._arcGrid = arcs.length ? new Array(PCB_GRID_CELLS) : null;
      lyr._largeArcs = [];
      lyr._byNetArcs = new Map();
      lyr._arcStamp = arcs.length ? new Uint32Array(arcs.length) : null;
      lyr._arcStampId = 1;
      lyr._arcMeta = arcs.length ? new Array(arcs.length) : null;
      for (let ai = 0; ai < arcs.length; ai++) {
        const arc = arcs[ai];
        const [xs, ys, xe, ye, xc, yc, cw, width, nidx] = arc;
        const r = Math.hypot(xs - xc, ys - yc);
        const hw = width * 0.5;
        const fullCircle = Math.hypot(xs - xe, ys - ye) < 1e-6;
        const sa = fullCircle ? 0 : Math.atan2(ys - yc, xs - xc);
        const ea = fullCircle ? Math.PI * 2 : Math.atan2(ye - yc, xe - xc);
        const x0 = xc - r - hw, y0 = yc - r - hw, x1 = xc + r + hw, y1 = yc + r + hw;
        lyr._arcMeta[ai] = { r, sa, ea, acw: cw !== 0, x0, y0, x1, y1 };
        if (nidx > 0) {
          let arr = lyr._byNetArcs.get(nidx);
          if (!arr) { arr = []; lyr._byNetArcs.set(nidx, arr); }
          arr.push(ai);
        }
        gridInsert(lyr._arcGrid, lyr._largeArcs, ai, x0, y0, x1, y1, 24);
      }

      // Pads & Vias
      const pads = lyr.pads || [];
      lyr._padGrid = pads.length ? new Array(PCB_GRID_CELLS) : null;
      lyr._largePads = [];
      lyr._byNetPads = new Map();
      lyr._padStamp = pads.length ? new Uint32Array(pads.length) : null;
      lyr._padStampId = 1;
      lyr._vias = [];
      lyr._nonViaPads = [];
      const isDrillLyr = lyr.group === 'drill';
      let maxPadR = 0;
      for (let pi = 0; pi < pads.length; pi++) {
        const p = pads[pi];
        const hw = Math.max(p[3], p[4]) * 0.5;
        if (hw > maxPadR) maxPadR = hw;
        const nidx = p[6];
        if (nidx > 0) {
          let arr = lyr._byNetPads.get(nidx);
          if (!arr) { arr = []; lyr._byNetPads.set(nidx, arr); }
          arr.push(p);
        }
        if (isDrillLyr || p[7] === 1) lyr._vias.push(p);
        else lyr._nonViaPads.push(p);
        gridInsert(lyr._padGrid, lyr._largePads, pi, p[0] - hw, p[1] - hw, p[0] + hw, p[1] + hw, 16);
      }
      lyr._maxPadR = maxPadR;
    }

    // Compute full-board overview bitmap geometry and reset caches
    if (typeof initPcbOverviewGeometry === 'function') initPcbOverviewGeometry();
    if (typeof invalidatePcbCache === 'function') invalidatePcbCache();
  }

  function layerHasNet(lyr, nidx) {
    if (!lyr || nidx === undefined) return false;
    if (lyr._byNetPads && lyr._byNetLines && lyr._byNetArcs && lyr._byNetPolys) {
      return lyr._byNetPads.has(nidx) || lyr._byNetLines.has(nidx) || lyr._byNetArcs.has(nidx) || lyr._byNetPolys.has(nidx);
    }
    return lyr.pads.some(p => p[6] === nidx) || lyr.lines.some(s => s[5] === nidx) || lyr.arcs.some(a => a[8] === nidx) || lyr.polys.some(s => s.n === nidx);
  }

  function getImgW(img) {
    return img ? (img.naturalWidth || img.width || 0) : 0;
  }
  function getImgH(img) {
    return img ? (img.naturalHeight || img.height || 0) : 0;
  }

  let schBgIndexStatus = '';
  let schHiResTile = null;
  let schHiResTimer = 0;
  let schHiResSeq = 0;
  let schHiResPendingKey = '';

  function disposeSchHiResTile(tile) {
    if (!tile || !tile.img) return;
    if (typeof ImageBitmap !== 'undefined' && tile.img instanceof ImageBitmap) {
      try { tile.img.close(); } catch (_) {}
    } else if (typeof HTMLCanvasElement !== 'undefined' && tile.img instanceof HTMLCanvasElement) {
      tile.img.width = 0;
      tile.img.height = 0;
    }
  }

  function clearSchHiResTile() {
    schHiResSeq++;
    schHiResPendingKey = '';
    if (schHiResTimer) { clearTimeout(schHiResTimer); schHiResTimer = 0; }
    if (schHiResTile) {
      disposeSchHiResTile(schHiResTile);
      schHiResTile = null;
    }
  }

  function revokeActiveObjectUrls() {
    schBgIndexStatus = '';
    clearSchHiResTile();
    const rt = CP_DATA?.schematic?._pdfRuntime;
    if (rt && typeof rt.destroy === 'function') {
      try { rt.destroy(); } catch (_) {}
    }
    const pages = CP_DATA?.schematic?.pages;
    if (!Array.isArray(pages)) return;
    for (const pg of pages) {
      if (pg && typeof pg.png === 'string' && pg.png.startsWith('blob:')) {
        try { URL.revokeObjectURL(pg.png); } catch (_) {}
      }
    }
  }
  window.addEventListener('pagehide', revokeActiveObjectUrls);

  function getViewportStorageKey() {
    const did = (CP_DATA && CP_DATA.design_id)
      ? String(CP_DATA.design_id).replace(/[^A-Za-z0-9_-]+/g, '_')
      : 'board';
    return `hw_cp_viewports_${did}_v1`;
  }

  function getCopperLayers() {
    return (CP_DATA?.pcb?.layers || []).filter(l => l.group === 'copper');
  }

  function getTopCopperName() {
    const cu = getCopperLayers();
    return CP_DATA?.pcb?.top_copper || cu.find(l => l.side === 'top')?.name || cu[0]?.name || '';
  }

  function getBotCopperName() {
    const cu = getCopperLayers();
    if (CP_DATA?.pcb?.bot_copper) return CP_DATA.pcb.bot_copper;
    const bySide = cu.find(l => l.side === 'bot')?.name;
    if (bySide) return bySide;
    return cu.length >= 2 ? cu[cu.length - 1].name : '';
  }

  function getFirstInnerCopperName() {
    const cu = getCopperLayers();
    const inner = cu.find(l => l.side === 'inner') || cu.find(l => l.name !== getTopCopperName() && l.name !== getBotCopperName());
    return inner?.name || cu[1]?.name || cu[0]?.name || '';
  }

  function findPcbLayerNameCI(targetName) {
    const low = String(targetName || '').toLowerCase();
    const hit = (CP_DATA?.pcb?.layers || []).find(l => l.name.toLowerCase() === low);
    return hit ? hit.name : null;
  }

  function getEdgeLayerName() {
    return findPcbLayerNameCI('Edge.Cuts') || 'Edge.Cuts';
  }

  function getFrontCourtyardName() {
    return findPcbLayerNameCI('F.Courtyard') || 'F.Courtyard';
  }

  function getBackCourtyardName() {
    return findPcbLayerNameCI('B.Courtyard') || 'B.Courtyard';
  }

  function getActiveVirtualLayers() {
    return VIRTUAL_LAYERS.filter(v => !findPcbLayerNameCI(v.name));
  }

  function isTopLayer(name) {
    if (!name) return false;
    if (name.toLowerCase() === 'f.courtyard') return true;
    const l = layerByName[name];
    if (l && l.side) return l.side === 'top';
    return name === getTopCopperName();
  }

  function isBotLayer(name) {
    if (!name) return false;
    if (name.toLowerCase() === 'b.courtyard') return true;
    const l = layerByName[name];
    if (l && l.side) return l.side === 'bot';
    return name === getBotCopperName();
  }

  function isSelected(type, id) {
    return state.selection.some(s => s.type === type && s.id === id);
  }
  function getSelectedCompSet() {
    const out = new Set();
    state.selection.forEach(s => {
      if (s.type === 'comp') out.add(s.id);
      else if (s.type === 'pin' && s.ref) out.add(s.ref);
    });
    return out;
  }
  function getSelectedNetIdxSet() {
    const out = new Set();
    state.selection.forEach(s => {
      if (s.type === 'net') {
        const idx = netNameToIdx[s.id];
        if (idx !== undefined) out.add(idx);
      } else if (s.type === 'pin' && s.net) {
        const idx = netNameToIdx[s.net];
        if (idx !== undefined) out.add(idx);
      }
    });
    return out;
  }
  function getSelectedNetNameSet() {
    const out = new Set();
    state.selection.forEach(s => {
      if (s.type === 'net') out.add(s.id);
      else if (s.type === 'pin' && s.net) out.add(s.net);
    });
    return out;
  }
  function getSelectedPinSet() {
    const out = new Set();
    state.selection.forEach(s => { if (s.type === 'pin') out.add(s.id); });
    return out;
  }
  function resolvePinMeta(ref, pin, netHint, portHint) {
    const c = ownGet(compByRef, ref);
    const b = ownGet(CP_DATA?.bom, ref);
    const pcbPin = c?.pins?.find(p => String(p.pin) === String(pin)) || null;
    const edifPin = b?.edif_pins?.find(p => String(p.pin) === String(pin)) || null;
    return {
      ref,
      pin: String(pin),
      port: portHint || edifPin?.port || '',
      net: netHint || pcbPin?.net || edifPin?.net || '',
      pcbPin,
    };
  }

  function classifyNet(name) {
    const u = (name || '').replace(/^\/+/, '').toUpperCase();
    if (
      u === 'GND' || u === 'VSS' || u === 'PGND' || u === 'AGND' || u === 'DGND' ||
      /^(?:VDD|VCC|VBAT|VBUS|VIN|VOUT|VSYS|PWR)/.test(u) ||
      /^\d+V\d*/.test(u) || u.includes('VAA') || u.includes('VREF') || u.includes('BUCK') || u.includes('LDO')
    ) return 'Power';
    if (
      u.includes('CSI') || u.includes('MIPI') || u.includes('USB') || u.includes('ETH') ||
      u.includes('PCIE') || u.includes('DDR') || u.includes('LVDS') || u.includes('HDMI') ||
      u.includes('CLK') || u.includes('MHZ') || u.includes('GHZ') || u.includes('OSC') || u.includes('XTAL')
    ) return 'High-Speed / Clock';
    if (
      u.includes('I2C') || u.includes('SDA') || u.includes('SCL') || u.includes('SPI') ||
      u.includes('UART') || u.includes('CAN') || u.includes('GPIO') || u.includes('HSD') ||
      u.includes('TRIG') || u.includes('RESET') || u.includes('RST') || u.includes('_PG') || u.includes('_EN')
    ) return 'Control / Bus';
    return 'Default';
  }

  function netColor(name) {
    const cls = classifyNet(name);
    if (cls === 'Power') return '#F59E0B';
    if (cls === 'High-Speed / Clock') return '#38BDF8';
    if (cls === 'Control / Bus') return '#34D399';
    return '#94A3B8';
  }

  function hexToGray(hex, alpha) {
    const h = hex.replace('#', '');
    const r = parseInt(h.substring(0, 2), 16) || 128;
    const g = parseInt(h.substring(2, 4), 16) || 128;
    const b = parseInt(h.substring(4, 6), 16) || 128;
    const lum = Math.round(0.299 * r + 0.587 * g + 0.114 * b);
    const v = Math.min(200, Math.max(70, lum));
    return `rgba(${v},${v},${v},${alpha})`;
  }

  function hexToRgba(hex, alpha) {
    const h = hex.replace('#', '');
    const r = parseInt(h.substring(0, 2), 16) || 200;
    const g = parseInt(h.substring(2, 4), 16) || 200;
    const b = parseInt(h.substring(4, 6), 16) || 200;
    return `rgba(${r},${g},${b},${alpha})`;
  }

  function brightenHex(hex, factor) {
    const h = hex.replace('#', '');
    const r = Math.min(255, Math.round((parseInt(h.substring(0, 2), 16) || 180) * factor + 55));
    const g = Math.min(255, Math.round((parseInt(h.substring(2, 4), 16) || 180) * factor + 55));
    const b = Math.min(255, Math.round((parseInt(h.substring(4, 6), 16) || 180) * factor + 55));
    return `rgb(${r},${g},${b})`;
  }

  function boardCenterX() {
    if (!CP_DATA) return 0;
    const [xmin, , xmax] = CP_DATA.pcb.bbox;
    return (xmin + xmax) * 0.5;
  }

  function pcbToScreen(px, py) {
    const fx = state.flipBoard ? (2 * boardCenterX() - px) : px;
    return [state.pcbCam.x + fx * state.pcbCam.scale, state.pcbCam.y - py * state.pcbCam.scale];
  }

  function screenToPcb(sx, sy) {
    const rawX = (sx - state.pcbCam.x) / state.pcbCam.scale;
    const px = state.flipBoard ? (2 * boardCenterX() - rawX) : rawX;
    return [px, (state.pcbCam.y - sy) / state.pcbCam.scale];
  }

  // Component boundary boxes & designators ONLY when Top or Bottom layer is currently displayed
  function getCompVisibility() {
    let showTop = false;
    let showBot = false;
    const topCu = getTopCopperName();
    const botCu = getBotCopperName();
    const fCy = getFrontCourtyardName();
    const bCy = getBackCourtyardName();

    if (state.dimMode === 'hide' || state.dimMode === 'dim') {
      showTop = isTopLayer(state.activeLayer) && state.layerVis[state.activeLayer] !== false;
      showBot = isBotLayer(state.activeLayer) && state.layerVis[state.activeLayer] !== false;
    } else {
      showTop = (topCu ? state.layerVis[topCu] !== false : false) || (state.activeLayer === fCy && state.layerVis[fCy] !== false);
      showBot = (botCu ? state.layerVis[botCu] !== false : false) || (state.activeLayer === bCy && state.layerVis[bCy] !== false);
    }
    return {
      top: showTop && state.objects.footprintsFront && state.layerVis[fCy] !== false,
      bot: showBot && state.objects.footprintsBack && state.layerVis[bCy] !== false,
    };
  }

  async function loadData(forceRebuild = false) {
    if (location.protocol.startsWith('http') && !window.__STANDALONE_PWA__) {
      try {
        const endpoint = forceRebuild ? '/api/crossprobe/rebuild' : '/api/crossprobe/data';
        const resp = await fetch(endpoint, { cache: 'no-cache' });
        if (resp.ok) {
          CP_DATA = await resp.json();
          setupFromData();
          return;
        }
      } catch (_) {}
    }
    if (window.__CROSSPROBE_DATA__) {
      CP_DATA = window.__CROSSPROBE_DATA__;
      setupFromData();
    } else {
      schProps.innerHTML = '<div class="cp-empty-state">No design files loaded.<br/>Open <strong>Add new files</strong> to drop or select VisECAD (<code>.ccz</code>) or Generic (SCH PDF, Fabrication output file, BOM, Netlist) files.</div>';
    }
  }

  function getOrderedLayers() {
    const layers = CP_DATA?.pcb?.layers || [];
    return [
      ...layers.filter(l => l.group === 'copper'),
      ...layers.filter(l => l.group === 'drill'),
      ...layers.filter(l => l.group !== 'copper' && l.group !== 'drill'),
      ...getActiveVirtualLayers(),
    ];
  }

  function getDataCapabilities(data = CP_DATA) {
    if (!data) return { hasSch: false, hasPcb: false, has3d: false, has3dModel: false };
    const hasSch = Boolean(data.schematic && Array.isArray(data.schematic.pages) && data.schematic.pages.length > 0);
    const hasPcb = Boolean(
      data.pcb &&
      ((Array.isArray(data.pcb.layers) && data.pcb.layers.length > 0) ||
        (Array.isArray(data.pcb.profile) && data.pcb.profile.length > 0) ||
        (Array.isArray(data.pcb.components) && data.pcb.components.length > 0))
    );
    const has3dModel = Boolean(data.model3d && Array.isArray(data.model3d.meshes) && data.model3d.meshes.length > 0);
    const has3d = has3dModel || hasPcb;
    return { hasSch, hasPcb, has3d, has3dModel };
  }

  const pcbAppTablist = initAccessibleTablist(document.getElementById('cp-pcb-app-tabs'), {
    getKey: (b) => b.dataset.appTab,
    onActivate: (target) => {
      if (target === 'parts') renderPcbComponentList();
    },
  });

  function setPcbAppTab(target) {
    pcbAppTablist.activate(target, false);
  }

  const arAppTablist = initAccessibleTablist(document.getElementById('cp-ar-app-tabs'), {
    getKey: (b) => b.dataset.arTab,
    onActivate: (target) => {
      if (target === 'parts') {
        if (arCompListDirty || !arCompList?.querySelector('[data-ar-ref]')) renderArComponentList();
        else syncComponentListSelection(arCompList, v3d.selectedRefs, 'data-ar-ref');
      }
      if (target === 'nets') {
        if (arNetsDirty || !arNetsList?.querySelector('[data-net-name]')) buildArNetsPanel();
        else syncNetListSelection();
      }
    },
  });

  function setArAppTab(target) {
    arAppTablist.activate(target, false);
  }

  function setupFromData() {
    if (!CP_DATA) return;
    const { hasSch, hasPcb } = getDataCapabilities(CP_DATA);
    compByRef = Object.create(null);
    (CP_DATA.pcb.components || []).forEach(c => { compByRef[c.refdes] = c; });
    netNameToIdx = Object.create(null);
    (CP_DATA.pcb.nets || []).forEach((n, idx) => { netNameToIdx[n] = idx; });
    layerByName = Object.create(null);
    (CP_DATA.pcb.layers || []).forEach(l => {
      layerByName[l.name] = l;
      if (state.layerVis[l.name] === undefined) state.layerVis[l.name] = true;
    });
    virtualByName = Object.create(null);
    getActiveVirtualLayers().forEach(v => {
      virtualByName[v.name] = v;
      if (state.layerVis[v.name] === undefined) state.layerVis[v.name] = true;
    });
    buildPcbIndices();

    const pages = CP_DATA.schematic.pages || [];
    let defaultPage = 0;
    pages.forEach((pg, idx) => {
      if (defaultPage === 0 && pg.hotspots.some(h => h.k === 'c')) defaultPage = idx;
    });
    if (pendingPageNum !== null) {
      const matchIdx = pages.findIndex(pg => Number(pg.page) === pendingPageNum);
      if (matchIdx >= 0) defaultPage = matchIdx;
      state.hierExpanded = true;
      pendingPageNum = null;
    }
    state.pageIdx = defaultPage;

    if (hasPcb) {
      const ordered = getOrderedLayers();
      const firstCopper = ordered.find(l => l.group === 'copper') || ordered[0];
      if (firstCopper) {
        setActiveLayer(firstCopper.name, { skipRender: true });
      }
      buildKcLayersPanel();
      buildKcObjectsPanel();
      renderPcbComponentList();
      buildKcNetsPanel();
    } else {
      layerSwatch.style.background = 'transparent';
      activeLayerLbl.textContent = '—';
      activeLayerLbl.title = '';
      activeLayerLbl.classList.remove('cp-layer-sm');
      kcLayersList.innerHTML = '<div class="cp-empty-state" role="listitem" style="padding:10px;font-size:11.5px;">No PCB file loaded.</div>';
      buildKcObjectsPanel();
      renderPcbComponentList();
      kcNetsList.innerHTML = '';
      kcNetClasses.innerHTML = '';
    }
    buildSchHierarchy();
    renderSchProperties();
    refreshViewportsDropdown();

    updateMastheadHeight();
    resizeCanvases();
    if (hasSch) loadSchematicPage(state.pageIdx);
    updateSchPageNavButtons();
    updatePcbLayerNavButtons();
    if (hasPcb) fitPcb();
    renderAll();

    // Start progressive background wire/pin indexing for lazy-loaded PDF schematics
    const pdfRt = CP_DATA?.schematic?._pdfRuntime;
    if (hasSch && pdfRt && typeof pdfRt.startBackgroundAnalysis === 'function') {
      const totalPgs = pdfRt.numPages || pages.length;
      if (pdfRt.getAnalyzedCount() < totalPgs) {
        schBgIndexStatus = ` · Indexing wires ${pdfRt.getAnalyzedCount()}/${totalPgs}`;
        updateFooters();
      }
      pdfRt.startBackgroundAnalysis(
        (donePageNum, doneCount, totalCount) => {
          if (CP_DATA?.schematic?._pdfRuntime !== pdfRt) return;
          schBgIndexStatus = doneCount < totalCount ? ` · Indexing wires ${doneCount}/${totalCount}` : '';
          const curPg = CP_DATA?.schematic?.pages?.[state.pageIdx];
          if (curPg && Number(curPg.page) === Number(donePageNum)) {
            renderSchematic();
          }
          updateFooters();
        },
        () => {
          if (CP_DATA?.schematic?._pdfRuntime !== pdfRt) return;
          schBgIndexStatus = '';
          updateFooters();
        }
      );
    }
  }

  function updateMastheadHeight() {
    const mhEl = document.querySelector('.masthead');
    const mh = mhEl ? (mhEl.offsetHeight || 62) : 0;
    document.documentElement.style.setProperty('--cp-masthead-h', `${mh}px`);
  }

  // ── SHARED ACCESSIBLE SIDEBAR LIST HELPER ────────────────────────────
  function captureSidebarListFocus(listEl) {
    if (!listEl) return null;
    const ae = document.activeElement;
    if (!ae || !listEl.contains(ae)) return null;
    if (ae.classList.contains('cp-tree-root')) return { key: '__root__', role: 'root' };
    const row = ae.closest('[data-sb-item-key]');
    if (!row) return null;
    const key = row.getAttribute('data-sb-item-key');
    let role = 'primary';
    if (ae.classList.contains('cp-kc-eye')) role = 'eye';
    else if (ae.tagName === 'INPUT' && ae.type === 'color') role = 'color';
    return { key, role };
  }

  function syncSidebarListRovingTabindex(listEl, preferredKey = null) {
    if (!listEl) return;
    const rows = Array.from(listEl.querySelectorAll('.cp-sb-row'));
    if (!rows.length) return;
    let targetRow = null;
    if (preferredKey !== null && preferredKey !== undefined) {
      const k = String(preferredKey);
      targetRow = rows.find(r => r.getAttribute('data-sb-item-key') === k) || null;
    }
    if (!targetRow && document.activeElement && listEl.contains(document.activeElement)) {
      targetRow = document.activeElement.closest('.cp-sb-row');
    }
    if (!targetRow) {
      targetRow = rows.find(r => r.classList.contains('active')) || rows[0];
    }
    rows.forEach(r => {
      const isTarget = r === targetRow;
      const ti = isTarget ? 0 : -1;
      const btn = r.querySelector('.cp-sb-row-btn');
      if (btn) btn.tabIndex = ti;
      r.querySelectorAll('.cp-kc-eye, input[type="color"]').forEach(ctrl => {
        ctrl.tabIndex = ti;
      });
    });
  }

  function restoreSidebarListFocus(listEl, focusSnap) {
    if (!listEl || !focusSnap) return;
    let target = null;
    if (focusSnap.role === 'root') {
      target = listEl.querySelector('.cp-tree-root');
    } else {
      const row = Array.from(listEl.querySelectorAll('[data-sb-item-key]'))
        .find(el => el.getAttribute('data-sb-item-key') === focusSnap.key);
      if (row) {
        syncSidebarListRovingTabindex(listEl, focusSnap.key);
        if (focusSnap.role === 'eye') target = row.querySelector('.cp-kc-eye');
        else if (focusSnap.role === 'color') target = row.querySelector('input[type="color"]');
        else target = row.querySelector('.cp-sb-row-btn');
      }
    }
    if (target && typeof target.focus === 'function') {
      target.focus({ preventScroll: true });
    }
  }

  function createSidebarListRow({
    rowClass = 'cp-kc-layer-row',
    active = false,
    itemKey = '',
    dataset = null,
    attrs = null,
    title = '',
    ariaState = null,
    leadingControls = [],
    primaryContent = [],
    trailingControls = [],
    onActivate = null,
  }) {
    const row = document.createElement('div');
    row.setAttribute('role', 'listitem');
    row.className = `${rowClass} cp-sb-row${active ? ' active' : ''}`;
    row.setAttribute('data-sb-item-key', String(itemKey));
    if (dataset) {
      for (const [k, v] of Object.entries(dataset)) row.dataset[k] = v;
    }
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) row.setAttribute(k, v);
    }

    leadingControls.forEach(ctrl => {
      if (ctrl) row.appendChild(ctrl);
    });

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'cp-sb-row-btn';
    btn.tabIndex = -1;
    if (title) btn.title = title;
    if (ariaState === 'current-page') {
      if (active) btn.setAttribute('aria-current', 'page');
    } else if (ariaState === 'current-true') {
      if (active) btn.setAttribute('aria-current', 'true');
    } else if (ariaState === 'pressed') {
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    }

    primaryContent.forEach(node => {
      if (node) btn.appendChild(node);
    });
    if (typeof onActivate === 'function') {
      btn.addEventListener('click', onActivate);
    }
    row.appendChild(btn);

    trailingControls.forEach(ctrl => {
      if (ctrl) row.appendChild(ctrl);
    });

    return { row, btn };
  }

  function bindSidebarListKeyboardNav(listEl, { selectOnFocus = false } = {}) {
    if (!listEl || listEl.dataset.sbNavBound === '1') return;
    listEl.dataset.sbNavBound = '1';
    listEl.dataset.sbSelectOnFocus = selectOnFocus ? '1' : '0';

    listEl.addEventListener('focusin', (e) => {
      const row = e.target && e.target.closest ? e.target.closest('.cp-sb-row') : null;
      if (row && listEl.contains(row)) {
        syncSidebarListRovingTabindex(listEl, row.getAttribute('data-sb-item-key'));
      }
    });

    listEl.addEventListener('keydown', (e) => {
      const target = e.target;
      if (!target || !listEl.contains(target)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;

      // Preserve global Shift+Arrow page/layer/selection stepping from anywhere,
      // including when focus is inside a sidebar list.
      if (e.shiftKey && ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
        return;
      }

      const isPrimaryBtn = target.classList && target.classList.contains('cp-sb-row-btn');
      const isEyeBtn = target.classList && target.classList.contains('cp-kc-eye');
      if (!isPrimaryBtn && !isEyeBtn) {
        if ([' ', 'Enter', 'Home', 'End', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
          e.stopPropagation();
        }
        return;
      }

      if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Home' || e.key === 'End') {
        const curRow = target.closest('.cp-sb-row');
        const curBtn = isPrimaryBtn ? target : (curRow ? curRow.querySelector('.cp-sb-row-btn') : null);
        const btns = Array.from(listEl.querySelectorAll('.cp-sb-row-btn'));
        const idx = curBtn ? btns.indexOf(curBtn) : -1;
        if (idx < 0 || !btns.length) return;
        let nextIdx = idx;
        if (e.key === 'ArrowDown') nextIdx = Math.min(btns.length - 1, idx + 1);
        else if (e.key === 'ArrowUp') nextIdx = Math.max(0, idx - 1);
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = btns.length - 1;

        e.preventDefault();
        e.stopPropagation();

        if (nextIdx !== idx && btns[nextIdx]) {
          const nextBtn = btns[nextIdx];
          const nextRow = nextBtn.closest('.cp-sb-row');
          if (nextRow) syncSidebarListRovingTabindex(listEl, nextRow.getAttribute('data-sb-item-key'));
          nextBtn.focus();
          nextBtn.scrollIntoView({ block: 'nearest' });
          if (listEl.dataset.sbSelectOnFocus === '1') {
            nextBtn.click();
          }
        }
        return;
      }

      if (!isPrimaryBtn) {
        if ([' ', 'Enter', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
          e.stopPropagation();
        }
        return;
      }

      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        e.stopPropagation();
        return;
      }

      if (e.key === ' ') {
        e.preventDefault();
        e.stopPropagation();
        const row = target.closest('.cp-sb-row');
        const eye = row ? row.querySelector('.cp-kc-eye') : null;
        if (!e.shiftKey && eye) {
          eye.click();
          return;
        }
        target.dispatchEvent(new MouseEvent('click', {
          bubbles: true,
          cancelable: true,
          shiftKey: e.shiftKey,
        }));
        return;
      }

      if (e.key === 'Enter') {
        e.preventDefault();
        e.stopPropagation();
        target.dispatchEvent(new MouseEvent('click', {
          bubbles: true,
          cancelable: true,
          shiftKey: e.shiftKey,
        }));
      }
    });
  }

  // ── KICAD PCB APPEARANCE PANEL BUILDERS ─────────────────────────────
  function buildKcLayersPanel() {
    const focusSnap = captureSidebarListFocus(kcLayersList);
    bindSidebarListKeyboardNav(kcLayersList, { selectOnFocus: false });
    kcLayersList.innerHTML = '';
    const ordered = getOrderedLayers();
    ordered.forEach(l => {
      const isAct = l.name === state.activeLayer;

      const arrow = document.createElement('span');
      arrow.className = 'cp-kc-arrow';
      arrow.setAttribute('aria-hidden', 'true');
      arrow.textContent = isAct ? '▶' : '';

      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = l.name;

      const swLab = document.createElement('label');
      swLab.className = 'cp-kc-swatch-pick';
      swLab.style.background = l.color;
      swLab.title = `Change ${l.name} color`;

      const colInp = document.createElement('input');
      colInp.type = 'color';
      colInp.value = /^#[0-9a-f]{6}$/i.test(l.color || '') ? l.color : '#888888';
      colInp.setAttribute('aria-label', swLab.title);
      colInp.addEventListener('input', ev => {
        const nextCol = ev.target.value;
        l.color = nextCol;
        swLab.style.background = nextCol;
        if (l.name === state.activeLayer && layerSwatch) {
          layerSwatch.style.background = nextCol;
        }
        l._ovKey = '';
        l._ovDone = false;
        invalidatePcbCache();
        scheduleRenderPcb();
      });
      swLab.appendChild(colInp);

      const vis = state.layerVis[l.name] !== false;
      const eye = createVisibilityToggle(l.name, vis, () => {
        const nextVis = !(state.layerVis[l.name] !== false);
        state.layerVis[l.name] = nextVis;
        invalidatePcbCache();
        updatePcbHint();
        updateFooters();
        scheduleRenderPcb();
        return nextVis;
      });

      const { row } = createSidebarListRow({
        rowClass: 'cp-kc-layer-row',
        active: isAct,
        itemKey: l.name,
        dataset: { layer: l.name },
        title: l.label,
        ariaState: 'current-true',
        leadingControls: [arrow, swLab, eye],
        primaryContent: [nm],
        onActivate: () => setActiveLayer(l.name),
      });
      kcLayersList.appendChild(row);
    });
    syncSidebarListRovingTabindex(kcLayersList, state.activeLayer);
    restoreSidebarListFocus(kcLayersList, focusSnap);
  }

  function buildKcObjectsPanel() {
    const items = [
      { key: 'tracks', label: 'Tracks', alphaKey: 'tracksAlpha' },
      { key: 'vias', label: 'Vias', alphaKey: 'viasAlpha' },
      { key: 'pads', label: 'Pads', alphaKey: 'padsAlpha' },
      { key: 'zones', label: 'Zones', alphaKey: 'zonesAlpha' },
      { key: 'filledShapes', label: 'Filled Shapes', alphaKey: 'filledShapesAlpha' },
      { key: 'footprintsFront', label: 'Footprints Front' },
      { key: 'footprintsBack', label: 'Footprints Back' },
      { key: 'values', label: 'Values' },
      { key: 'references', label: 'References' },
      { key: 'netNames', label: 'Net Names' },
    ];
    kcObjectsList.innerHTML = '';
    items.forEach(it => {
      const row = document.createElement('div');
      row.className = 'cp-kc-obj-row';

      const vis = !!state.objects[it.key];
      const eye = createVisibilityToggle(it.label, vis, () => {
        const nextVis = !state.objects[it.key];
        state.objects[it.key] = nextVis;
        updateFooters();
        renderPcb();
        return nextVis;
      });

      const lbl = document.createElement('span');
      lbl.className = 'cp-kc-obj-lbl';
      lbl.textContent = it.label;

      row.appendChild(eye);
      row.appendChild(lbl);

      if (it.alphaKey) {
        const slider = document.createElement('input');
        slider.type = 'range';
        slider.min = '10';
        slider.max = '100';
        slider.value = String(Math.round((state.objects[it.alphaKey] || 1) * 100));
        slider.className = 'cp-kc-slider';
        slider.setAttribute('aria-label', `${it.label} opacity`);
        slider.addEventListener('input', () => {
          state.objects[it.alphaKey] = Number(slider.value) / 100;
          scheduleRenderPcb({ interacting: true });
        });
        row.appendChild(slider);
      }
      row.addEventListener('click', e => {
        if (e.target && e.target.closest && e.target.closest('input')) return;
        eye.focus({ preventScroll: true });
      });
      kcObjectsList.appendChild(row);
    });
  }

  let arMountedFlag = false;
  let arPropsDirty = false;
  let lastArPropsPayload = null;
  let arNetsDirty = true;
  let arCompListDirty = true;

  function renderNetsInto(listEl, classesEl, filterTxt, { showEye = true } = {}) {
    if (!CP_DATA || !listEl) return;
    const focusSnap = captureSidebarListFocus(listEl);
    bindSidebarListKeyboardNav(listEl, { selectOnFocus: true });
    listEl.innerHTML = '';
    const selNetNames = new Set();
    for (const s of state.selection) {
      if (s.type === 'net') selNetNames.add(s.id);
    }
    const nets = (CP_DATA.pcb.nets || []).filter(n => n && n !== '$NONE$' && (!filterTxt || n.toLowerCase().includes(filterTxt)));
    const listFrag = document.createDocumentFragment();
    nets.forEach(name => {
      const isAct = selNetNames.has(name);
      const sw = document.createElement('span');
      sw.className = 'cp-kc-swatch';
      sw.setAttribute('aria-hidden', 'true');
      sw.style.background = netColor(name);

      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = name;

      const leadingControls = [sw];
      if (showEye) {
        const vis = !state.hiddenNets.has(name);
        const eye = createVisibilityToggle(name, vis, () => {
          const nextVis = state.hiddenNets.has(name);
          if (nextVis) state.hiddenNets.delete(name);
          else state.hiddenNets.add(name);
          rebuildNetVisMask();
          renderPcb();
          return nextVis;
        });
        leadingControls.push(eye);
      }

      const { row } = createSidebarListRow({
        rowClass: 'cp-kc-layer-row',
        active: isAct,
        itemKey: name,
        dataset: { netName: name, net: name },
        title: name,
        ariaState: 'pressed',
        leadingControls,
        primaryContent: [nm],
      });
      listFrag.appendChild(row);
    });
    listEl.appendChild(listFrag);
    syncSidebarListRovingTabindex(listEl, focusSnap ? focusSnap.key : null);
    restoreSidebarListFocus(listEl, focusSnap);

    if (!classesEl) return;
    const classes = ['Power', 'High-Speed / Clock', 'Control / Bus', 'Default'];
    classesEl.innerHTML = '';
    const clsFrag = document.createDocumentFragment();
    classes.forEach(cls => {
      const row = document.createElement('div');
      row.className = 'cp-kc-layer-row';
      const vis = !state.hiddenClasses.has(cls);
      const eye = createVisibilityToggle(cls, vis, () => {
        const nextVis = state.hiddenClasses.has(cls);
        if (nextVis) state.hiddenClasses.delete(cls);
        else state.hiddenClasses.add(cls);
        rebuildNetVisMask();
        renderPcb();
        return nextVis;
      });
      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = cls;
      row.appendChild(eye);
      row.appendChild(nm);
      row.addEventListener('click', () => {
        eye.focus({ preventScroll: true });
      });
      clsFrag.appendChild(row);
    });
    classesEl.appendChild(clsFrag);
  }

  function buildArNetsPanel() {
    if (!CP_DATA || !arNetsList) return;
    const filterTxt = (netFilterInput?.value || arNetFilterInput?.value || '').trim().toLowerCase();
    renderNetsInto(arNetsList, null, filterTxt, { showEye: false });
    arNetsDirty = false;
  }

  function buildKcNetsPanel() {
    if (!CP_DATA) return;
    const filterTxt = (netFilterInput?.value || arNetFilterInput?.value || '').trim().toLowerCase();
    renderNetsInto(kcNetsList, kcNetClasses, filterTxt, { showEye: true });
    if (arMountedFlag) {
      renderNetsInto(arNetsList, null, filterTxt, { showEye: false });
      arNetsDirty = false;
    } else {
      arNetsDirty = true;
    }
  }

  function syncNetListSelection() {
    const selNetNames = new Set();
    for (const s of state.selection) {
      if (s.type === 'net') selNetNames.add(s.id);
    }
    const updateList = (listEl) => {
      if (!listEl) return;
      const rows = listEl.querySelectorAll('[data-net-name]');
      for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const active = selNetNames.has(row.dataset.netName);
        row.classList.toggle('active', active);
        const btn = row.querySelector('.cp-sb-row-btn');
        if (btn) btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      }
    };
    updateList(kcNetsList);
    if (arMountedFlag) {
      if (arNetsDirty) buildArNetsPanel();
      else updateList(arNetsList);
    }
  }

  if (kcNetsList) {
    kcNetsList.addEventListener('click', (e) => {
      const row = e.target.closest('[data-net-name]');
      if (!row) return;
      const name = row.dataset.netName;
      if (!name) return;
      if (e.target.closest('.cp-kc-eye')) return;
      selectEntity('net', name, { jumpSchPage: true, multi: e.shiftKey });
      if (!e.shiftKey) focusSelectionOnPcb();
    });
  }
  if (arNetsList) {
    arNetsList.addEventListener('click', (e) => {
      const row = e.target.closest('[data-net-name]');
      if (!row) return;
      const name = row.dataset.netName;
      if (!name) return;
      selectEntity('net', name, { jumpSchPage: true, multi: e.shiftKey });
      if (!e.shiftKey) focusSelectionOnPcb();
    });
  }

  // ── KICAD SCHEMATIC PANEL BUILDERS (READ-ONLY PROJECT DATA) ─────────
  function buildSchHierarchy() {
    if (!CP_DATA) return;
    const focusSnap = captureSidebarListFocus(schHierarchy);
    bindSidebarListKeyboardNav(schHierarchy, { selectOnFocus: false });
    const rootName = CP_DATA.design_id || CP_DATA.schematic?.source || 'Schematic';
    const pages = CP_DATA.schematic?.pages || [];
    schHierarchy.innerHTML = '';
    const rootItem = document.createElement('div');
    rootItem.setAttribute('role', 'listitem');
    const rootEl = document.createElement('button');
    rootEl.type = 'button';
    rootEl.className = 'cp-tree-root';
    rootEl.setAttribute('aria-expanded', state.hierExpanded ? 'true' : 'false');
    rootEl.innerHTML = `<span aria-hidden="true">${state.hierExpanded ? '▾' : '▸'}</span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(rootName)}</span>`;
    rootEl.addEventListener('click', () => {
      state.hierExpanded = !state.hierExpanded;
      buildSchHierarchy();
    });
    rootItem.appendChild(rootEl);
    schHierarchy.appendChild(rootItem);

    if (state.hierExpanded) {
      pages.forEach((pg, idx) => {
        const dot = document.createElement('span');
        dot.className = 'cp-tree-dot';
        dot.setAttribute('aria-hidden', 'true');

        const lbl = document.createElement('span');
        lbl.style.overflow = 'hidden';
        lbl.style.textOverflow = 'ellipsis';
        lbl.style.whiteSpace = 'nowrap';
        lbl.textContent = `${pg.title} (page ${pg.page})`;

        const { row } = createSidebarListRow({
          rowClass: 'cp-tree-node',
          active: idx === state.pageIdx,
          itemKey: String(idx),
          ariaState: 'current-page',
          primaryContent: [dot, lbl],
          onActivate: () => loadSchematicPage(idx),
        });
        schHierarchy.appendChild(row);
      });
    }
    syncSidebarListRovingTabindex(schHierarchy, String(state.pageIdx));
    restoreSidebarListFocus(schHierarchy, focusSnap);
  }

  function propRow(label, valHtml) {
    return `<tr><td>${escHtml(label)}</td><td>${valHtml}</td></tr>`;
  }
  function propRowHtml(labelHtml, valHtml) {
    return `<tr><td>${labelHtml}</td><td>${valHtml}</td></tr>`;
  }

  function bindPropsEvents(container, reportComp) {
    if (!container) return;
    const dsBtn = container.querySelector('[data-open-ds-btn]');
    if (dsBtn && reportComp && typeof window.openDatasheetLightbox === 'function') {
      dsBtn.addEventListener('click', () => window.openDatasheetLightbox(reportComp));
    }
    container.querySelectorAll('[data-jump-comp]').forEach(btn => {
      btn.addEventListener('click', e => {
        selectEntity('comp', btn.dataset.jumpComp, { jumpSchPage: true, multi: e.shiftKey });
        if (!e.shiftKey) focusSelectionOnPcb();
      });
    });
    container.querySelectorAll('[data-jump-net]').forEach(btn => {
      btn.addEventListener('click', e => {
        selectEntity('net', btn.dataset.jumpNet, { jumpSchPage: false, multi: e.shiftKey });
        if (!e.shiftKey) focusSelectionOnPcb();
      });
    });
    container.querySelectorAll('[data-jump-pin]').forEach(btn => {
      btn.addEventListener('click', e => {
        selectEntity('pin', btn.dataset.jumpPin, {
          ref: btn.dataset.pinRef,
          pin: btn.dataset.pinNum,
          net: btn.dataset.pinNet,
          port: btn.dataset.pinPort,
          jumpSchPage: true,
          multi: e.shiftKey,
        });
        if (!e.shiftKey) { focusSelectionOnSch(); focusSelectionOnPcb(); }
      });
    });
    container.querySelectorAll('[data-jump-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        const pnum = Number(btn.dataset.jumpPage);
        const idx = (CP_DATA.schematic.pages || []).findIndex(p => p.page === pnum);
        if (idx >= 0) loadSchematicPage(idx);
      });
    });
    container.querySelectorAll('[data-jump-layer]').forEach(btn => {
      btn.addEventListener('click', () => setActiveLayer(btn.dataset.jumpLayer));
    });
    container.querySelectorAll('[data-rm-id]').forEach(btn => {
      btn.addEventListener('click', () => {
        const t = btn.dataset.rmType;
        const id = btn.dataset.rmId;
        state.selection = state.selection.filter(s => !(s.type === t && s.id === id));
        renderSchProperties();
        syncNetListSelection();
        updatePcbHint();
        updateFooters();
        sync3dSelection(false);
        if (typeof syncArSelection === 'function') syncArSelection();
        renderAll();
      });
    });
  }

  function flushArPropsOutput() {
    if (!arMountedFlag || !arProps || !arPropsType || !lastArPropsPayload) return;
    arProps.scrollTop = 0;
    arPropsType.textContent = lastArPropsPayload.typeText;
    arProps.innerHTML = lastArPropsPayload.html;
    if (lastArPropsPayload.bindEvents) {
      bindPropsEvents(arProps, lastArPropsPayload.reportComp);
    }
    arPropsDirty = false;
  }

  function setPropsOutputs(typeText, html, reportComp = null, pcbIdleOverride = null) {
    schProps.scrollTop = 0;
    schPropsType.textContent = typeText;
    schProps.innerHTML = html;
    bindPropsEvents(schProps, reportComp);
    const pcbHtml = pcbIdleOverride ? pcbIdleOverride.html : html;
    if (pcbProps && pcbPropsType) {
      pcbProps.scrollTop = 0;
      if (pcbIdleOverride) {
        pcbPropsType.textContent = pcbIdleOverride.typeText;
        pcbProps.innerHTML = pcbHtml;
      } else {
        pcbPropsType.textContent = typeText;
        pcbProps.innerHTML = pcbHtml;
        bindPropsEvents(pcbProps, reportComp);
      }
    }
    if (arProps && arPropsType) {
      lastArPropsPayload = {
        typeText: pcbIdleOverride ? pcbIdleOverride.typeText : typeText,
        html: pcbHtml,
        reportComp: pcbIdleOverride ? null : reportComp,
        bindEvents: !pcbIdleOverride,
      };
      if (arMountedFlag) {
        flushArPropsOutput();
      } else {
        arPropsDirty = true;
      }
    }
  }

  function renderSchProperties() {
    if (!CP_DATA) return;
    const { hasSch, hasPcb } = getDataCapabilities(CP_DATA);

    if (!state.selection.length) {
      const pg = CP_DATA.schematic?.pages?.[state.pageIdx];
      const nc = pg ? pg.hotspots.filter(h => h.k === 'c').length : 0;
      const nn = pg ? pg.hotspots.filter(h => h.k === 'n').length : 0;
      const nw = pg?.wires ? pg.wires.length : 0;
      const np = pg?.pins ? pg.pins.length : 0;
      const schIdleHtml = hasSch ? `
        <details class="cp-prop-grp" open>
          <summary>Sheet Info</summary>
          <table class="cp-prop-tbl">
            ${propRow('Sheet', escHtml(pg ? `${pg.title} (P${pg.page})` : '—'))}
            ${propRow('Source', escHtml(CP_DATA.schematic?.source || '—'))}
            ${propRow('Components', String(nc))}
            ${propRow('Net Labels', String(nn))}
            ${nw ? propRow('Traceable Nets', String(nw)) : ''}
            ${np ? propRow('Symbol Pins', String(np)) : ''}
          </table>
        </details>
        <div class="cp-helper-text">
          Click a symbol, pin, wire trace, or net label to ${hasPcb ? 'cross-probe' : 'inspect'}.<br/>
          <strong>⇧ + Click</strong>: multi-select.<br/>
          <strong>Esc</strong> or empty click: clear selection.
        </div>` : `<div class="cp-empty-state" style="font-size:11.5px;">No schematic loaded (PCB-only mode).</div>`;

      const pcbNetCount = (CP_DATA.pcb?.nets || []).filter(n => n && n !== '$NONE$').length;
      const pcbCompCount = (CP_DATA.pcb?.components || []).length;
      const pcbLayerCount = (CP_DATA.pcb?.layers || []).length;
      const pcbIdleHtml = hasPcb ? `
        <details class="cp-prop-grp" open>
          <summary>Board Info</summary>
          <table class="cp-prop-tbl">
            ${propRow('Design', escHtml(CP_DATA.design_id || '—'))}
            ${propRow('Source', escHtml(CP_DATA.pcb?.source || '—'))}
            ${propRow('Components', String(pcbCompCount))}
            ${propRow('Nets', String(pcbNetCount))}
            ${propRow('Layers', String(pcbLayerCount))}
          </table>
        </details>
        <div class="cp-helper-text">
          Click a footprint, pad, track, or copper zone to inspect properties.<br/>
          <strong>⇧ + Click</strong>: multi-select.<br/>
          <strong>Esc</strong> or empty click: clear selection.
        </div>` : `<div class="cp-empty-state" style="font-size:11.5px;">No PCB file loaded (Schematic-only mode).</div>`;

      setPropsOutputs(
        hasSch ? 'Schematic Sheet' : 'Board Info',
        schIdleHtml,
        null,
        { typeText: 'Board Info', html: pcbIdleHtml }
      );
      return;
    }

    let chipsHtml = '';
    if (state.selection.length > 1) {
      chipsHtml = `
        <details class="cp-prop-grp" open>
          <summary>Selection (${state.selection.length} items)</summary>
          <div style="padding:6px 8px;display:flex;flex-wrap:wrap;gap:4px;">
            ${state.selection.map(s => `<span class="cp-sel-chip">${s.type === 'comp' ? '⬚' : s.type === 'pin' ? '◉' : '〰'} ${escHtml(s.id)} <button type="button" data-rm-type="${s.type}" data-rm-id="${escHtml(s.id)}" title="Remove">×</button></span>`).join('')}
          </div>
        </details>`;
    }

    const latest = state.selection[state.selection.length - 1];
    if (latest.type === 'comp') {
      const ref = latest.id;
      const c = ownGet(compByRef, ref);
      const b = ownGet(CP_DATA.bom, ref) || {};
      const fp = c?.pkg || b.package || '';
      const libLink = (b.library && b.cell) ? `${b.library}:${b.cell}` : (b.dxdb_lib || b.library || '');
      const placement = c ? `${c.side.toUpperCase()} (${c.x.toFixed(2)}, ${c.y.toFixed(2)}) mm · ${c.rot}°` : '';
      const globalData = (typeof DATA !== 'undefined' ? DATA : null);
      const reportComp = (globalData && globalData.components) ? ownGet(globalData.components, ref) : null;
      const dsPdf = (reportComp && reportComp.pdf) ? reportComp.pdf : (b.pdf || null);
      const safeDsPdf = safeHref(dsPdf);
      const hasDs = Boolean(safeDsPdf);

      const rows = [];
      rows.push(propRow('Reference', escHtml(ref)));
      if (b.mpn || c?.part) rows.push(propRow('MPN', escHtml(b.mpn || c?.part || '')));
      if (b.mfg) rows.push(propRow('Manufacturer', escHtml(b.mfg)));
      if (b.value) rows.push(propRow('Value', escHtml(b.value)));
      if (b.tolerance) rows.push(propRow('Tolerance', escHtml(b.tolerance)));
      if (b.voltage) rows.push(propRow('Voltage', escHtml(b.voltage)));
      if (b.dielectric) rows.push(propRow('Dielectric', escHtml(b.dielectric)));
      if (b.desc) rows.push(propRow('Description', escHtml(b.desc)));
      if (fp) rows.push(propRow('Footprint', escHtml(fp)));
      if (libLink) rows.push(propRow('Library', escHtml(libLink)));
      if (b.status) rows.push(propRow('Status', escHtml(b.status)));
      if (placement) rows.push(propRow('PCB Placement', escHtml(placement)));
      if (hasDs) {
        if (reportComp && reportComp.pdf && typeof window.openDatasheetLightbox === 'function') {
          rows.push(propRow('Datasheet', `<button type="button" class="cp-kc-link-btn" data-open-ds-btn="1">Open PDF ↗</button>`));
        } else {
          rows.push(propRow('Datasheet', `<a class="cp-kc-link-btn" style="text-decoration:none;display:inline-block;" href="${escHtml(safeDsPdf)}" target="_blank" rel="noopener noreferrer">Open PDF ↗</a>`));
        }
      }

      const pinMap = new Map();
      const addPin = (rawPin, rawPort, rawNet) => {
        const pin = String(rawPin || '').trim();
        const port = String(rawPort || '').trim();
        const net = String(rawNet || '').trim();
        const key = pin || port;
        if (!key) return;
        const existing = pinMap.get(key);
        if (!existing) {
          pinMap.set(key, { pin, port, net });
        } else {
          if (!existing.pin && pin) existing.pin = pin;
          if (!existing.port && port) existing.port = port;
          if (!existing.net && net) existing.net = net;
        }
      };
      (b.edif_pins || []).forEach(pn => addPin(pn.pin, pn.port, pn.net));
      (c?.pins || []).forEach(pn => addPin(pn.pin, '', pn.net));
      const pinsList = Array.from(pinMap.values()).sort((a, bPin) =>
        String(a.pin || a.port).localeCompare(String(bPin.pin || bPin.port), undefined, { numeric: true, sensitivity: 'base' })
      );

      const typeLbl = state.selection.length > 1
        ? `Selected (${state.selection.length}) · ${ref}`
        : `${hasSch ? 'Symbol' : 'Component'} · ${ref}`;
      const html = `
        ${chipsHtml}
        <details class="cp-prop-grp" open>
          <summary>Component Data</summary>
          <table class="cp-prop-tbl">${rows.join('')}</table>
        </details>
        ${pinsList.length ? `
          <details class="cp-prop-grp" open>
            <summary>Connected Nets (${pinsList.length} pins)</summary>
            <table class="cp-prop-tbl">
              ${pinsList.map(pn => {
                const pinId = pn.pin || pn.port || '';
                const pinLabel = (pn.pin && pn.port && String(pn.port) !== String(pn.pin))
                  ? `${pn.pin} · ${pn.port}`
                  : (pn.pin || pn.port || '?');
                return propRowHtml(
                  `<button type="button" class="cp-kc-link-btn" data-jump-pin="${escHtml(ref + '.' + pinId)}" data-pin-ref="${escHtml(ref)}" data-pin-num="${escHtml(pn.pin || pinId)}" data-pin-net="${escHtml(pn.net || '')}" data-pin-port="${escHtml(pn.port || '')}" title="${escHtml(pinLabel)}">${escHtml(pinLabel)}</button>`,
                  pn.net ? `<button type="button" class="cp-kc-link-btn" data-jump-net="${escHtml(pn.net)}">${escHtml(pn.net)}</button>` : 'NC'
                );
              }).join('')}
            </table>
          </details>` : ''}`;
      setPropsOutputs(typeLbl, html, reportComp);
    } else if (latest.type === 'pin') {
      const meta = resolvePinMeta(latest.ref, latest.pin, latest.net, latest.port);
      const c = ownGet(compByRef, meta.ref);
      const b = ownGet(CP_DATA.bom, meta.ref) || {};
      const schPgs = ownGet(CP_DATA.schematic?.pin_pages, latest.id) || ownGet(CP_DATA.schematic?.comp_pages, meta.ref) || [];
      const padPos = meta.pcbPin ? `${c ? c.side.toUpperCase() + ' ' : ''}(${meta.pcbPin.x.toFixed(2)}, ${meta.pcbPin.y.toFixed(2)}) mm` : '';
      const typeLbl = state.selection.length > 1
        ? `Selected (${state.selection.length}) · ${latest.id}`
        : `Pin · ${latest.id}`;
      const html = `
        ${chipsHtml}
        <details class="cp-prop-grp" open>
          <summary>Component Pin</summary>
          <table class="cp-prop-tbl">
            ${propRow('Component', `<button type="button" class="cp-kc-link-btn" data-jump-comp="${escHtml(meta.ref)}">${escHtml(meta.ref)}</button>${b.value ? ' · ' + escHtml(b.value) : ''}`)}
            ${propRow('Pin Number', escHtml(meta.pin))}
            ${meta.port ? propRow('Port Name', escHtml(meta.port)) : ''}
            ${propRow('Connected Net', meta.net ? `<button type="button" class="cp-kc-link-btn" data-jump-net="${escHtml(meta.net)}">${escHtml(meta.net)}</button>` : 'NC')}
            ${padPos ? propRow('PCB Pad', escHtml(padPos)) : ''}
            ${schPgs.length ? propRow('Schematic Pages', schPgs.map(p => `<button type="button" class="cp-kc-link-btn" data-jump-page="${p}">P${p}</button>`).join(' ')) : ''}
          </table>
        </details>`;
      setPropsOutputs(typeLbl, html);
    } else {
      const net = latest.id;
      const nidx = ownGet(netNameToIdx, net);
      const hitLayers = hasPcb ? (CP_DATA.pcb.layers || []).filter(l => layerHasNet(l, nidx)) : [];
      const schPgs = ownGet(CP_DATA.schematic?.net_pages, net) || [];
      const edifPins = ownGet(CP_DATA.edif_nets, net) || [];
      const pcbComps = (CP_DATA.pcb.components || []).filter(c => c.nets.includes(net)).map(c => c.refdes);
      const edifComps = edifPins.map(ep => String(ep).split('.')[0]).filter(Boolean);
      const comps = Array.from(new Set([...pcbComps, ...edifComps])).sort((a, b) =>
        a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' })
      );

      const typeLbl = state.selection.length > 1
        ? `Selected (${state.selection.length}) · ${net}`
        : `Net · ${net}`;
      const html = `
        ${chipsHtml}
        <details class="cp-prop-grp" open>
          <summary>Net Data</summary>
          <table class="cp-prop-tbl">
            ${propRow('Net Name', escHtml(net))}
            ${propRow('Net Class', escHtml(classifyNet(net)))}
            ${schPgs.length ? propRow('Schematic Pages', schPgs.map(p => `<button type="button" class="cp-kc-link-btn" data-jump-page="${p}">P${p}</button>`).join(' ')) : ''}
            ${hitLayers.length ? propRow('PCB Layers', hitLayers.map(l => `<button type="button" class="cp-kc-link-btn" data-jump-layer="${escHtml(l.name)}">${escHtml(l.name)}</button>`).join(' ')) : ''}
          </table>
        </details>
        <details class="cp-prop-grp" open>
          <summary>Connected Components (${comps.length})</summary>
          <div style="padding:6px 8px;display:flex;flex-wrap:wrap;gap:4px;">
            ${comps.slice(0, 36).map(r => `<button type="button" class="cp-kc-link-btn" data-jump-comp="${escHtml(r)}">${escHtml(r)}</button>`).join('')}
          </div>
          ${edifPins.length ? `<div class="cp-meta-muted" style="padding:2px 8px 8px;font-size:10.5px;font-family:var(--font-mono);">Pins (${edifPins.length}): ${escHtml(edifPins.slice(0, 14).join(', '))}${edifPins.length > 14 ? '…' : ''}</div>` : ''}
        </details>`;
      setPropsOutputs(typeLbl, html);
    }
  }

  function updateSchPageNavButtons() {
    const pages = CP_DATA?.schematic?.pages || [];
    const hasPages = pages.length > 0;
    if (schPrevPageBtn) schPrevPageBtn.disabled = !hasPages || state.pageIdx <= 0;
    if (schNextPageBtn) schNextPageBtn.disabled = !hasPages || state.pageIdx >= pages.length - 1;
  }

  function updatePcbLayerNavButtons() {
    const ordered = getOrderedLayers();
    const curIdx = ordered.findIndex(l => l.name === state.activeLayer);
    const valid = ordered.length > 0 && curIdx >= 0;
    if (pcbPrevLayerBtn) pcbPrevLayerBtn.disabled = !valid || curIdx <= 0;
    if (pcbNextLayerBtn) pcbNextLayerBtn.disabled = !valid || curIdx >= ordered.length - 1;
  }

  function stepSchematicPage(delta) {
    const pages = CP_DATA?.schematic?.pages || [];
    if (!pages.length) return false;
    const nextIdx = Math.max(0, Math.min(pages.length - 1, state.pageIdx + delta));
    if (nextIdx !== state.pageIdx) {
      loadSchematicPage(nextIdx);
      const activeNode = schHierarchy.querySelector('.cp-tree-node.active');
      if (activeNode) activeNode.scrollIntoView({ block: 'nearest' });
      return true;
    }
    updateSchPageNavButtons();
    return false;
  }

  function stepSidebarContent(pane, delta) {
    const ae = document.activeElement;
    if (pane === '3d') {
      const partsPane = document.getElementById('cp-3d-tab-parts');
      if (partsPane && partsPane.classList.contains('active') && view3dCompList) {
        const rows = Array.from(view3dCompList.querySelectorAll('[data-3d-ref]'));
        if (!rows.length) return false;
        const curIdx = rows.findIndex(r => r.classList.contains('active'));
        const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
        const ref = rows[nextIdx]?.getAttribute('data-3d-ref');
        if (!ref) return false;
        selectEntity('comp', ref, { jumpSchPage: true, from3d: true });
        focus3dComponent(ref);
        const updated = Array.from(view3dCompList.querySelectorAll('[data-3d-ref]')).find(r => r.getAttribute('data-3d-ref') === ref);
        if (updated) updated.scrollIntoView({ block: 'nearest' });
        return true;
      }
      const netsPane = document.getElementById('cp-3d-tab-nets');
      if (netsPane && netsPane.classList.contains('active') && view3dNetsList) {
        const rows = Array.from(view3dNetsList.querySelectorAll('[data-3d-net]'));
        if (!rows.length) return false;
        const curIdx = rows.findIndex(r => r.classList.contains('active'));
        const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
        const netName = rows[nextIdx]?.getAttribute('data-3d-net');
        if (!netName) return false;
        selectEntity('net', netName, { hitKind: 'Net', jumpSchPage: true, from3d: true });
        const updated = Array.from(view3dNetsList.querySelectorAll('[data-3d-net]')).find(r => r.getAttribute('data-3d-net') === netName);
        if (updated) updated.scrollIntoView({ block: 'nearest' });
        return true;
      }
      return false;
    }

    if (pane === 'pcb') {
      const partsPane = document.getElementById('cp-app-parts');
      if (partsPane && partsPane.classList.contains('active') && kcCompList) {
        const rows = Array.from(kcCompList.querySelectorAll('[data-pcb-ref]'));
        if (!rows.length) return false;
        const curIdx = rows.findIndex(r => r.classList.contains('active'));
        const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
        const ref = rows[nextIdx]?.getAttribute('data-pcb-ref');
        if (!ref) return false;
        selectEntity('comp', ref, { jumpSchPage: true });
        focusSelectionOnPcb();
        const updated = Array.from(kcCompList.querySelectorAll('[data-pcb-ref]')).find(r => r.getAttribute('data-pcb-ref') === ref);
        if (updated) updated.scrollIntoView({ block: 'nearest' });
        return true;
      }
      const netsPane = document.getElementById('cp-app-nets');
      if (netsPane && netsPane.classList.contains('active')) {
        if (ae && kcNetClasses && kcNetClasses.contains(ae)) {
          const rows = Array.from(kcNetClasses.querySelectorAll('.cp-kc-layer-row'));
          if (!rows.length) return false;
          const curIdx = rows.findIndex(r => r.contains(ae));
          const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
          const nextRow = rows[nextIdx];
          if (!nextRow) return false;
          nextRow.scrollIntoView({ block: 'nearest' });
          const nextEye = nextRow.querySelector('.cp-kc-eye');
          if (nextEye) nextEye.focus({ preventScroll: true });
          return true;
        }
        if (kcNetsList) {
          const rows = Array.from(kcNetsList.querySelectorAll('.cp-kc-layer-row[data-net]'));
          if (!rows.length) return false;
          let curIdx = rows.findIndex(r => r.classList.contains('active'));
          if (curIdx < 0 && ae && kcNetsList.contains(ae)) {
            curIdx = rows.findIndex(r => r.contains(ae));
          }
          const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
          const nextNet = rows[nextIdx]?.dataset.net;
          if (!nextNet) return false;
          selectEntity('net', nextNet, { jumpSchPage: true });
          focusSelectionOnPcb();
          const updated = Array.from(kcNetsList.querySelectorAll('.cp-kc-layer-row[data-net]')).find(r => r.dataset.net === nextNet);
          if (updated) {
            updated.scrollIntoView({ block: 'nearest' });
            const nextEye = updated.querySelector('.cp-kc-eye');
            if (nextEye) nextEye.focus({ preventScroll: true });
          }
          return true;
        }
      }
      const objectsPane = document.getElementById('cp-app-objects');
      if (objectsPane && objectsPane.classList.contains('active') && kcObjectsList) {
        const rows = Array.from(kcObjectsList.querySelectorAll('.cp-kc-obj-row'));
        if (!rows.length) return false;
        const curIdx = rows.findIndex(r => (ae && r.contains(ae)) || r.classList.contains('active'));
        const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
        const nextRow = rows[nextIdx];
        if (!nextRow) return false;
        rows.forEach((r, idx) => r.classList.toggle('active', idx === nextIdx));
        nextRow.scrollIntoView({ block: 'nearest' });
        const nextEye = nextRow.querySelector('.cp-kc-eye');
        if (nextEye) nextEye.focus({ preventScroll: true });
        return true;
      }
      return false;
    }
    return false;
  }

  function stepSidebarSelection(pane, delta) {
    const ae = document.activeElement;
    // Shift+ArrowUp/Down steps layers only (parts/nets use plain ArrowUp/Down).
    if (pane === '3d') {
      if (view3dLayersList) {
        const rows = Array.from(view3dLayersList.querySelectorAll('.cp-kc-layer-row[data-layer3d]'));
        if (!rows.length) return false;
        const curIdx = rows.findIndex(r => r.classList.contains('active') || r.dataset.layer3d === v3d.pcbActiveLayer);
        const nextIdx = curIdx < 0 ? 0 : Math.max(0, Math.min(rows.length - 1, curIdx + delta));
        const nextRow = rows[nextIdx];
        if (!nextRow) return false;
        const nextName = nextRow.dataset.layer3d;
        v3d.pcbActiveLayer = nextName;
        rows.forEach(r => {
          const act = r.dataset.layer3d === nextName;
          r.classList.toggle('active', act);
          const arr = r.querySelector('.cp-kc-arrow');
          if (arr) arr.textContent = act ? '▶' : '';
          const btn = r.querySelector('.cp-sb-row-btn');
          if (btn) {
            if (act) btn.setAttribute('aria-current', 'true');
            else btn.removeAttribute('aria-current');
          }
        });
        syncSidebarListRovingTabindex(view3dLayersList, nextName);
        nextRow.scrollIntoView({ block: 'nearest' });
        if (ae && view3dLayersList.contains(ae)) {
          const nextEye = nextRow.querySelector('.cp-kc-eye');
          if (nextEye) nextEye.focus({ preventScroll: true });
        }
        request3dRender();
        return true;
      }
      return false;
    }

    if (pane === 'pcb') {
      const ordered = getOrderedLayers();
      if (!ordered.length) return false;
      stepPcbLayer(delta);
      return true;
    }
    return false;
  }

  function stepPcbLayer(delta) {
    const ordered = getOrderedLayers();
    if (!ordered.length) return false;
    const curIdx = ordered.findIndex(l => l.name === state.activeLayer);
    const nextIdx = curIdx < 0
      ? 0
      : Math.max(0, Math.min(ordered.length - 1, curIdx + delta));
    if (nextIdx !== curIdx) {
      setActiveLayer(ordered[nextIdx].name);
      const activeRow = kcLayersList.querySelector('.cp-kc-layer-row.active');
      if (activeRow) {
        activeRow.scrollIntoView({ block: 'nearest' });
        const ae = document.activeElement;
        if (ae !== pcbPrevLayerBtn && ae !== pcbNextLayerBtn && kcLayersList.offsetParent !== null) {
          const activeEye = activeRow.querySelector('.cp-kc-eye');
          if (activeEye) activeEye.focus({ preventScroll: true });
        }
      }
      return true;
    }
    updatePcbLayerNavButtons();
    return false;
  }

  function formatLayerLabel(name) {
    const s = String(name || '—');
    if (s.length > 15) return { text: s.slice(0, 12) + '...', small: true };
    if (s.length > 10) return { text: s, small: true };
    return { text: s, small: false };
  }

  function setActiveLayer(layerName, opts = {}) {
    const lyr = layerByName[layerName] || virtualByName[layerName];
    if (!lyr) return;
    state.activeLayer = layerName;
    layerSwatch.style.background = lyr.color;
    const fmt = formatLayerLabel(layerName);
    activeLayerLbl.textContent = fmt.text;
    activeLayerLbl.classList.toggle('cp-layer-sm', fmt.small);
    activeLayerLbl.title = layerName || '';
    kcLayersList.querySelectorAll('.cp-kc-layer-row').forEach(r => {
      const act = r.dataset.layer === layerName;
      r.classList.toggle('active', act);
      const arr = r.querySelector('.cp-kc-arrow');
      if (arr) arr.textContent = act ? '▶' : '';
      const btn = r.querySelector('.cp-sb-row-btn');
      if (btn) {
        if (act) btn.setAttribute('aria-current', 'true');
        else btn.removeAttribute('aria-current');
      }
    });
    syncSidebarListRovingTabindex(kcLayersList, layerName);
    updatePcbLayerNavButtons();
    if (!opts.skipRender) {
      updatePcbHint();
      updateFooters();
      renderPcb();
    }
  }

  function applyLayerPreset(preset) {
    if (!preset) return;
    const all = getOrderedLayers();
    const topCu = getTopCopperName();
    const botCu = getBotCopperName();
    const innerCu = getFirstInnerCopperName();
    const edgeName = getEdgeLayerName();
    const fCyName = getFrontCourtyardName();
    const bCyName = getBackCourtyardName();

    if (preset === 'all') {
      all.forEach(l => { state.layerVis[l.name] = true; });
    } else if (preset === 'none') {
      all.forEach(l => { state.layerVis[l.name] = false; });
    } else if (preset === 'all_copper') {
      all.forEach(l => { state.layerVis[l.name] = (l.group === 'copper' || l.name === edgeName); });
      if (topCu) setActiveLayer(topCu, { skipRender: true });
    } else if (preset === 'inner_copper') {
      all.forEach(l => {
        const isInner = l.group === 'copper' && l.side === 'inner';
        state.layerVis[l.name] = (isInner || l.name === edgeName);
      });
      if (innerCu) setActiveLayer(innerCu, { skipRender: true });
    } else if (preset === 'front') {
      all.forEach(l => { state.layerVis[l.name] = (isTopLayer(l.name) || l.name === edgeName); });
      if (topCu) setActiveLayer(topCu, { skipRender: true });
    } else if (preset === 'back') {
      all.forEach(l => { state.layerVis[l.name] = (isBotLayer(l.name) || l.name === edgeName); });
      if (botCu) setActiveLayer(botCu, { skipRender: true });
    } else if (preset === 'front_assy') {
      all.forEach(l => {
        state.layerVis[l.name] = (l.name === fCyName || l.name === edgeName || (l.side === 'top' && l.group !== 'copper'));
      });
      state.objects.footprintsFront = true;
      setActiveLayer(fCyName, { skipRender: true });
    } else if (preset === 'back_assy') {
      all.forEach(l => {
        state.layerVis[l.name] = (l.name === bCyName || l.name === edgeName || (l.side === 'bot' && l.group !== 'copper'));
      });
      state.objects.footprintsBack = true;
      setActiveLayer(bCyName, { skipRender: true });
    }
    buildKcLayersPanel();
    buildKcObjectsPanel();
    updatePcbHint();
    updateFooters();
    renderPcb();
  }

  function loadSavedViewports() {
    try { return JSON.parse(sessionStorage.getItem(getViewportStorageKey()) || '{}'); }
    catch (_) { return {}; }
  }
  function saveViewportsMap(map) {
    try { sessionStorage.setItem(getViewportStorageKey(), JSON.stringify(map)); } catch (_) {}
  }
  function refreshViewportsDropdown() {
    const vps = loadSavedViewports();
    viewportsSel.innerHTML = '<option value="">— Viewports —</option><option value="__save__">Save viewport...</option><option value="__delete__">Delete viewport...</option>';
    Object.keys(vps).sort().forEach(name => {
      const opt = document.createElement('option');
      opt.value = name;
      opt.textContent = name;
      viewportsSel.appendChild(opt);
    });
  }

  let lastPcbHintMsg = '';

  function updatePcbHint() {
    if (!CP_DATA || !state.selection.length) {
      pcbHint.hidden = true;
      pcbHint.innerHTML = '';
      lastPcbHintMsg = '';
      return;
    }
    const latest = state.selection[state.selection.length - 1];
    if (latest.type === 'comp' || latest.type === 'pin') {
      const c = compByRef[latest.type === 'pin' ? latest.ref : latest.id];
      const vis = getCompVisibility();
      if (c && ((c.side === 'top' && !vis.top) || (c.side === 'bot' && !vis.bot))) {
        const fCyName = getFrontCourtyardName();
        const bCyName = getBackCourtyardName();
        const targetLyr = (c.side === 'top' ? getTopCopperName() : getBotCopperName())
          || (c.side === 'top' ? fCyName : bCyName);
        pcbHint.innerHTML = `<span><strong>${escHtml(c.refdes)}</strong> is on ${c.side.toUpperCase()} side (hidden on <code>${escHtml(state.activeLayer)}</code>):</span>`;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'cp-hint-btn';
        btn.textContent = `Show ${targetLyr}`;
        btn.addEventListener('click', () => {
          state.layerVis[targetLyr] = true;
          state.layerVis[c.side === 'top' ? fCyName : bCyName] = true;
          if (c.side === 'top') state.objects.footprintsFront = true;
          else state.objects.footprintsBack = true;
          buildKcLayersPanel();
          buildKcObjectsPanel();
          setActiveLayer(targetLyr);
        });
        pcbHint.appendChild(btn);
        pcbHint.hidden = false;
        const hintMsg = `${c.refdes} is on ${c.side.toUpperCase()} side (hidden on ${state.activeLayer}). Use Show ${targetLyr} to display it.`;
        if (hintMsg !== lastPcbHintMsg) {
          lastPcbHintMsg = hintMsg;
          announceStatus(hintMsg, { politeness: 'polite', dedupeKey: 'cp-pcb-hint' });
        }
        return;
      }
      pcbHint.hidden = true;
      pcbHint.innerHTML = '';
      lastPcbHintMsg = '';
      return;
    }

    if (state.dimMode !== 'hide') {
      pcbHint.hidden = true;
      pcbHint.innerHTML = '';
      lastPcbHintMsg = '';
      return;
    }
    const net = latest.id;
    const nidx = netNameToIdx[net];
    if (nidx === undefined) { pcbHint.hidden = true; lastPcbHintMsg = ''; return; }
    const hasOnActive = (lyr) => layerHasNet(lyr, nidx);
    const activeObj = layerByName[state.activeLayer];
    if (hasOnActive(activeObj)) {
      pcbHint.hidden = true;
      pcbHint.innerHTML = '';
      lastPcbHintMsg = '';
      return;
    }
    const matchingLayers = (CP_DATA.pcb.layers || []).filter(hasOnActive);
    if (!matchingLayers.length) {
      pcbHint.innerHTML = `<span>Net <strong>${escHtml(net)}</strong> has no geometry in PCB fabrication layers.</span>`;
      pcbHint.hidden = false;
      const hintMsg = `Net ${net} has no geometry in PCB fabrication layers.`;
      if (hintMsg !== lastPcbHintMsg) {
        lastPcbHintMsg = hintMsg;
        announceStatus(hintMsg, { politeness: 'polite', dedupeKey: 'cp-pcb-hint' });
      }
      return;
    }
    pcbHint.innerHTML = `<span>Hide mode: <strong>${escHtml(net)}</strong> not on <code>${escHtml(state.activeLayer)}</code> — jump to:</span>`;
    matchingLayers.forEach(l => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'cp-hint-btn';
      const dot = document.createElement('span');
      dot.style.width = '8px';
      dot.style.height = '8px';
      dot.style.borderRadius = '50%';
      dot.style.display = 'inline-block';
      dot.style.background = l.color;
      btn.appendChild(dot);
      btn.appendChild(document.createTextNode(String(l.name ?? '')));
      btn.addEventListener('click', () => {
        state.layerVis[l.name] = true;
        buildKcLayersPanel();
        setActiveLayer(l.name);
      });
      pcbHint.appendChild(btn);
    });
    pcbHint.hidden = false;
    const layerNames = matchingLayers.map(l => String(l.name ?? '')).filter(Boolean).join(', ');
    const hintMsg = `Hide mode: ${net} not on ${state.activeLayer}. Available layers: ${layerNames}.`;
    if (hintMsg !== lastPcbHintMsg) {
      lastPcbHintMsg = hintMsg;
      announceStatus(hintMsg, { politeness: 'polite', dedupeKey: 'cp-pcb-hint' });
    }
  }

  function updateFooters() {
    if (!CP_DATA) {
      if (schPageLbl) schPageLbl.textContent = 'Page —';
      return;
    }
    const pages = CP_DATA.schematic?.pages || [];
    const curPg = pages[state.pageIdx];
    if (schPageLbl) {
      schPageLbl.textContent = pages.length ? `Page ${curPg ? curPg.page : 1}/${pages.length}` : 'Page —';
    }
    const schZ = (state.schCam.scale * 3.2).toFixed(2);
    const rightMeta = `Z ${schZ} | Page ${curPg ? curPg.page : 1}/${pages.length}${schBgIndexStatus}`;
    let schHtml = '';
    if (state.selection.length > 1) {
      schHtml = `<span>Selected: <strong>${state.selection.length} items</strong> (${state.selection.slice(-3).map(s => escHtml(s.id)).join(', ')})</span><span>${rightMeta}</span>`;
    } else if (state.selection.length === 1 && state.selection[0].type === 'comp') {
      const ref = state.selection[0].id;
      const b = ownGet(CP_DATA.bom, ref) || {};
      const c = ownGet(compByRef, ref);
      schHtml = `<span>Ref: <strong>${escHtml(ref)}</strong>${b.value ? ' · Val: ' + escHtml(b.value) : ''}${c?.pkg || b.package ? ' · FP: ' + escHtml(c?.pkg || b.package) : ''}</span><span>${rightMeta}</span>`;
    } else if (state.selection.length === 1 && state.selection[0].type === 'pin') {
      const s = state.selection[0];
      schHtml = `<span>Pin: <strong>${escHtml(s.id)}</strong>${s.port ? ' (' + escHtml(s.port) + ')' : ''}${s.net ? ' · Net: ' + escHtml(s.net) : ' · NC'}</span><span>${rightMeta}</span>`;
    } else if (state.selection.length === 1 && state.selection[0].type === 'net') {
      const net = state.selection[0].id;
      schHtml = `<span>Net: <strong>${escHtml(net)}</strong> · Class: ${escHtml(classifyNet(net))}</span><span>${rightMeta}</span>`;
    } else {
      schHtml = `<span>Sheet: ${escHtml(curPg ? curPg.title : '—')}</span><span>${rightMeta}</span>`;
    }
    if (schHtml !== lastSchFooterHtml) {
      lastSchFooterHtml = schHtml;
      schFooter.innerHTML = schHtml;
    }

    const pcbZ = (state.pcbCam.scale / 12).toFixed(2);
    const vis = getCompVisibility();
    const pcbHtml = `<span>Z ${pcbZ} · X ${state.pcbCursor.x.toFixed(2)} mm · Y ${state.pcbCursor.y.toFixed(2)} mm · grid ${state.pcbGridMm.toFixed(2)} mm${state.flipBoard ? ' · FLIPPED' : ''}</span><span>Layer: ${escHtml(state.activeLayer || '—')} · Comps: T:${vis.top ? 'ON' : 'OFF'} B:${vis.bot ? 'ON' : 'OFF'}</span>`;
    if (pcbHtml !== lastPcbFooterHtml) {
      lastPcbFooterHtml = pcbHtml;
      pcbFooter.innerHTML = pcbHtml;
    }
  }

  function clearSelection() {
    if (!state.selection.length) return;
    state.selection = [];
    renderSchProperties();
    syncNetListSelection();
    updatePcbHint();
    updateFooters();
    sync3dSelection(false);
    if (typeof syncArSelection === 'function') syncArSelection();
    renderAll();
  }

  function selectEntity(type, id, opts = {}) {
    if (!type || !id) {
      clearSelection();
      return;
    }
    let item = { type, id, hitKind: opts.hitKind || '' };
    if (type === 'pin') {
      const dotIdx = String(id).indexOf('.');
      const ref = opts.ref || (dotIdx > 0 ? String(id).slice(0, dotIdx) : '');
      const pin = opts.pin || (dotIdx > 0 ? String(id).slice(dotIdx + 1) : '');
      const meta = resolvePinMeta(ref, pin, opts.net || '', opts.port || '');
      item = { type: 'pin', id: `${meta.ref}.${meta.pin}`, ref: meta.ref, pin: meta.pin, port: meta.port, net: meta.net, hitKind: opts.hitKind || 'Pin' };
    }
    if (opts.multi) {
      const idx = state.selection.findIndex(s => s.type === item.type && s.id === item.id);
      if (idx >= 0) state.selection.splice(idx, 1);
      else state.selection.push(item);
    } else {
      state.selection = [item];
    }

    if (opts.jumpSchPage && state.selection.length && CP_DATA) {
      let pgs = [];
      if (item.type === 'pin') {
        pgs = ownGet(CP_DATA.schematic.pin_pages, item.id) || ownGet(CP_DATA.schematic.comp_pages, item.ref) || [];
      } else {
        const map = item.type === 'comp' ? CP_DATA.schematic.comp_pages : CP_DATA.schematic.net_pages;
        pgs = ownGet(map, item.id) || [];
      }
      if (pgs.length > 0) {
        const curPageNum = CP_DATA.schematic.pages[state.pageIdx]?.page;
        if (!pgs.includes(curPageNum)) {
          const newIdx = CP_DATA.schematic.pages.findIndex(p => p.page === pgs[0]);
          if (newIdx >= 0) loadSchematicPage(newIdx);
        }
      }
    }
    renderSchProperties();
    syncNetListSelection();
    updatePcbHint();
    updateFooters();
    sync3dSelection(!opts.from3d);
    if (typeof syncArSelection === 'function') syncArSelection();
    renderAll();
  }

  let lastSchVpW = 0, lastSchVpH = 0;
  let lastPcbVpW = 0, lastPcbVpH = 0;

  function resizeCanvases() {
    refreshThemeColorCache();
    refreshVpRects();
    const dpr = window.devicePixelRatio || 1;
    let schResized = false;
    let pcbResized = false;

    const schRect = (schVpRect && schVpRect.width > 0) ? schVpRect : schVp.getBoundingClientRect();
    if (schRect.width > 0 && schRect.height > 0) {
      const nw = Math.round(schRect.width * dpr);
      const nh = Math.round(schRect.height * dpr);
      if (schCanvas.width !== nw || schCanvas.height !== nh) {
        if (lastSchVpW > 0 && lastSchVpH > 0) {
          state.schCam.x += (schRect.width - lastSchVpW) * 0.5;
          state.schCam.y += (schRect.height - lastSchVpH) * 0.5;
        }
        schCanvas.width = nw;
        schCanvas.height = nh;
        schResized = true;
      }
      lastSchVpW = schRect.width;
      lastSchVpH = schRect.height;
    }

    const pcbRect = (pcbVpRect && pcbVpRect.width > 0) ? pcbVpRect : pcbVp.getBoundingClientRect();
    if (pcbRect.width > 0 && pcbRect.height > 0) {
      const nw = Math.round(pcbRect.width * dpr);
      const nh = Math.round(pcbRect.height * dpr);
      if (pcbCanvas.width !== nw || pcbCanvas.height !== nh) {
        if (lastPcbVpW > 0 && lastPcbVpH > 0) {
          state.pcbCam.x += (pcbRect.width - lastPcbVpW) * 0.5;
          state.pcbCam.y += (pcbRect.height - lastPcbVpH) * 0.5;
        }
        pcbCanvas.width = nw;
        pcbCanvas.height = nh;
        pcbResized = true;
      }
      lastPcbVpW = pcbRect.width;
      lastPcbVpH = pcbRect.height;
    }

    return { schResized, pcbResized };
  }

  let loadPageSeq = 0;

  function loadSchematicPage(idx) {
    const pages = CP_DATA?.schematic?.pages || [];
    if (!pages[idx]) {
      updateSchPageNavButtons();
      return;
    }
    const seq = ++loadPageSeq;
    clearSchHiResTile();
    state.pageIdx = idx;
    buildSchHierarchy();
    updateSchPageNavButtons();
    if (!state.selection.length) renderSchProperties();
    updateFooters();
    const pg = pages[idx];

    const applyLoadedImg = (img) => {
      if (state.pageIdx !== idx || seq !== loadPageSeq) return;
      state.activeImg = img;
      fitSchematic();
      if (pendingFocusSch) {
        pendingFocusSch = false;
        focusSelectionOnSch();
      } else {
        renderSchematic();
      }
    };

    // Lazy on-demand PDF rendering (zero upfront 42-page rasterization)
    const pdfRt = CP_DATA?.schematic?._pdfRuntime;
    if (!pg.png && pdfRt && typeof pdfRt.renderPage === 'function') {
      state.activeImg = null;
      renderSchematic();
      pdfRt.renderPage(pg.page).then((entry) => {
        if (entry && entry.img) applyLoadedImg(entry.img);
      }).catch(() => {});
      if (typeof pdfRt.ensurePageAnalyzed === 'function' && !pdfRt.isPageAnalyzed(pg.page)) {
        pdfRt.ensurePageAnalyzed(pg.page).then((updated) => {
          if (updated && state.pageIdx === idx && CP_DATA?.schematic?._pdfRuntime === pdfRt) {
            renderSchematic();
          }
        }).catch(() => {});
      }
      return;
    }

    const cachedImg = state.imgCache.get(pg.png);
    if (cachedImg) {
      state.imgCache.delete(pg.png);
      state.imgCache.set(pg.png, cachedImg);
      applyLoadedImg(cachedImg);
      return;
    }
    const img = new Image();
    img.onload = () => {
      while (state.imgCache.size >= 6) {
        const oldestKey = state.imgCache.keys().next().value;
        const oldImg = state.imgCache.get(oldestKey);
        state.imgCache.delete(oldestKey);
        if (oldImg && oldImg !== state.activeImg) oldImg.src = '';
      }
      state.imgCache.set(pg.png, img);
      applyLoadedImg(img);
    };
    img.src = pg.png;
  }

  function focusSelectionOnSch() {
    if (!CP_DATA || !state.selection.length) return;
    const latest = state.selection[state.selection.length - 1];
    const pg = CP_DATA.schematic?.pages?.[state.pageIdx];
    if (!pg) return;
    let targetBox = null;
    if (latest.type === 'pin') {
      const pn = (pg.pins || []).find(p => p.ref === latest.ref && String(p.pin) === String(latest.pin));
      if (pn) targetBox = pn.b;
      else {
        const hs = (pg.hotspots || []).find(h => h.k === 'c' && h.id === latest.ref);
        if (hs) targetBox = hs.b;
      }
    } else {
      const targetKind = latest.type === 'comp' ? 'c' : 'n';
      const hs = (pg.hotspots || []).find(h => h.k === targetKind && h.id === latest.id);
      if (hs) {
        targetBox = hs.b;
      } else if (latest.type === 'net' && pg.wires) {
        const wNet = pg.wires.find(w => w.net === latest.id);
        if (wNet && wNet.segs && wNet.segs.length) {
          let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
          for (const s of wNet.segs) {
            x0 = Math.min(x0, s[0], s[2]); x1 = Math.max(x1, s[0], s[2]);
            y0 = Math.min(y0, s[1], s[3]); y1 = Math.max(y1, s[1], s[3]);
          }
          if (isFinite(x0)) targetBox = [x0, y0, x1, y1];
        }
      }
    }
    if (!targetBox) return;
    if (!state.activeImg) {
      pendingFocusSch = true;
      return;
    }
    const rect = schVp.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const img = state.activeImg;
    const nw = getImgW(img), nh = getImgH(img);
    if (!nw || !nh) return;
    const [x0, y0, x1, y1] = targetBox;
    const boxW = Math.max((x1 - x0) * nw, 40);
    const boxH = Math.max((y1 - y0) * nh, 24);
    const fitScale = Math.min((rect.width - 24) / nw, (rect.height - 24) / nh);
    const targetScale = Math.min(rect.width / (boxW * 6.0), rect.height / (boxH * 6.0), 1.4);
    state.schCam.scale = Math.max(targetScale, fitScale * 1.35);
    const cxImg = ((x0 + x1) * 0.5) * nw;
    const cyImg = ((y0 + y1) * 0.5) * nh;
    state.schCam.x = rect.width * 0.5 - cxImg * state.schCam.scale;
    state.schCam.y = rect.height * 0.5 - cyImg * state.schCam.scale;
    updateFooters();
    renderSchematic();
  }

  function fitSchematic() {
    const img = state.activeImg;
    if (!img) return;
    const nw = getImgW(img), nh = getImgH(img);
    if (!nw || !nh) return;
    const rect = schVp.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const pad = 12;
    const sx = (rect.width - pad * 2) / nw;
    const sy = (rect.height - pad * 2) / nh;
    state.schCam.scale = Math.min(sx, sy);
    state.schCam.x = (rect.width - nw * state.schCam.scale) * 0.5;
    state.schCam.y = (rect.height - nh * state.schCam.scale) * 0.5;
    updateFooters();
  }

  function fitPcb() {
    if (!CP_DATA) return;
    const [xmin, ymin, xmax, ymax] = CP_DATA.pcb.bbox;
    const bw = Math.max(xmax - xmin, 1);
    const bh = Math.max(ymax - ymin, 1);
    const rect = pcbVp.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const pad = 28;
    const scale = Math.min((rect.width - pad * 2) / bw, (rect.height - pad * 2) / bh);
    state.pcbCam.scale = scale;
    const cx = (xmin + xmax) * 0.5;
    const cy = (ymin + ymax) * 0.5;
    state.pcbCam.x = rect.width * 0.5 - cx * scale;
    state.pcbCam.y = rect.height * 0.5 + cy * scale;
    updateFooters();
  }

  function focusSelectionOnPcb() {
    if (!CP_DATA || !state.selection.length) return;
    const rect = pcbVp.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const latest = state.selection[state.selection.length - 1];

    if (latest.type === 'pin') {
      const c = ownGet(compByRef, latest.ref);
      if (!c) return;
      const vis = getCompVisibility();
      if ((c.side === 'top' && !vis.top) || (c.side === 'bot' && !vis.bot)) {
        const fCyName = getFrontCourtyardName();
        const bCyName = getBackCourtyardName();
        const target = (c.side === 'top' ? getTopCopperName() : getBotCopperName())
          || (c.side === 'top' ? fCyName : bCyName);
        state.layerVis[target] = true;
        state.layerVis[c.side === 'top' ? fCyName : bCyName] = true;
        if (c.side === 'top') state.objects.footprintsFront = true;
        else state.objects.footprintsBack = true;
        buildKcLayersPanel();
        buildKcObjectsPanel();
        setActiveLayer(target, { skipRender: true });
      }
      const pcbPin = (c.pins || []).find(p => String(p.pin) === String(latest.pin));
      const tx = pcbPin ? pcbPin.x : c.x;
      const ty = pcbPin ? pcbPin.y : c.y;
      const [xmin, ymin, xmax, ymax] = c.bbox;
      const w = Math.max(xmax - xmin, 1.5);
      const h = Math.max(ymax - ymin, 1.5);
      const scale = Math.min(rect.width / (w * 2.5), rect.height / (h * 2.5), 180);
      state.pcbCam.scale = Math.max(scale, 42);
      const fx = state.flipBoard ? (2 * boardCenterX() - tx) : tx;
      state.pcbCam.x = rect.width * 0.5 - fx * state.pcbCam.scale;
      state.pcbCam.y = rect.height * 0.5 + ty * state.pcbCam.scale;
      updatePcbHint();
      updateFooters();
      renderPcb();
      return;
    }
    if (latest.type === 'comp') {
      const c = compByRef[latest.id];
      if (!c) return;
      const vis = getCompVisibility();
      if ((c.side === 'top' && !vis.top) || (c.side === 'bot' && !vis.bot)) {
        const fCyName = getFrontCourtyardName();
        const bCyName = getBackCourtyardName();
        const target = (c.side === 'top' ? getTopCopperName() : getBotCopperName())
          || (c.side === 'top' ? fCyName : bCyName);
        state.layerVis[target] = true;
        state.layerVis[c.side === 'top' ? fCyName : bCyName] = true;
        if (c.side === 'top') state.objects.footprintsFront = true;
        else state.objects.footprintsBack = true;
        buildKcLayersPanel();
        buildKcObjectsPanel();
        setActiveLayer(target, { skipRender: true });
      }
      const [xmin, ymin, xmax, ymax] = c.bbox;
      const w = Math.max(xmax - xmin, 2.0);
      const h = Math.max(ymax - ymin, 2.0);
      const scale = Math.min(rect.width / (w * 3.5), rect.height / (h * 3.5), 160);
      state.pcbCam.scale = Math.max(scale, 28);
      const fx = state.flipBoard ? (2 * boardCenterX() - c.x) : c.x;
      state.pcbCam.x = rect.width * 0.5 - fx * state.pcbCam.scale;
      state.pcbCam.y = rect.height * 0.5 + c.y * state.pcbCam.scale;
      updatePcbHint();
      updateFooters();
      renderPcb();
    } else if (latest.type === 'net') {
      const nidx = netNameToIdx[latest.id];
      if (nidx === undefined) return;
      let xmin = Infinity, ymin = Infinity, xmax = -Infinity, ymax = -Infinity;
      const layersToScan = state.dimMode === 'hide'
        ? [layerByName[state.activeLayer]].filter(Boolean)
        : CP_DATA.pcb.layers;
      layersToScan.forEach(l => {
        const pads = l._byNetPads ? (l._byNetPads.get(nidx) || []) : l.pads;
        for (const p of pads) {
          if (p[6] === nidx) { xmin = Math.min(xmin, p[0]); xmax = Math.max(xmax, p[0]); ymin = Math.min(ymin, p[1]); ymax = Math.max(ymax, p[1]); }
        }
        const lines = l._byNetLines ? (l._byNetLines.get(nidx) || []) : l.lines;
        for (const s of lines) {
          if (s[5] === nidx) { xmin = Math.min(xmin, s[0], s[2]); xmax = Math.max(xmax, s[0], s[2]); ymin = Math.min(ymin, s[1], s[3]); ymax = Math.max(ymax, s[1], s[3]); }
        }
        if (l._byNetPolys) {
          const polys = l._byNetPolys.get(nidx) || [];
          for (const poly of polys) {
            if (poly._bbox) {
              xmin = Math.min(xmin, poly._bbox[0]); xmax = Math.max(xmax, poly._bbox[2]);
              ymin = Math.min(ymin, poly._bbox[1]); ymax = Math.max(ymax, poly._bbox[3]);
            }
          }
        }
      });
      if (!isFinite(xmin)) return;
      const w = Math.max(xmax - xmin, 2.5);
      const h = Math.max(ymax - ymin, 2.5);
      const scale = Math.min((rect.width - 80) / w, (rect.height - 80) / h, 140);
      state.pcbCam.scale = Math.max(scale, 18);
      const rawCx = (xmin + xmax) * 0.5;
      const fx = state.flipBoard ? (2 * boardCenterX() - rawCx) : rawCx;
      state.pcbCam.x = rect.width * 0.5 - fx * state.pcbCam.scale;
      state.pcbCam.y = rect.height * 0.5 + ((ymin + ymax) * 0.5) * state.pcbCam.scale;
      updateFooters();
      renderPcb();
    }
  }

  // ── CANVAS WATERMARK (rendered directly onto canvas so right-click "Save Image As..." preserves it) ──
  function drawCanvasWatermark(ctx, w, h, isPcb) {
    if (!ctx || w < 60 || h < 40) return;
    let c1 = '#38bdf8', c2 = '#c084fc', c3 = '#fb923c', tick = '#525660', ink = '#E3E3E3';
    if (!isPcb) {
      c1 = cachedWatermarkColors.c1;
      c2 = cachedWatermarkColors.c2;
      c3 = cachedWatermarkColors.c3;
      tick = cachedWatermarkColors.tick;
      ink = cachedWatermarkColors.ink;
    }

    const logoSize = 22;
    const gap = 6;
    const x0 = 12;
    const y0 = h - 10 - logoSize;

    ctx.save();
    ctx.globalAlpha = 0.25;

    ctx.save();
    ctx.translate(x0, y0);
    const s = logoSize / 32;
    ctx.scale(s, s);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    ctx.lineWidth = 2.4;
    ctx.strokeStyle = c1;
    ctx.beginPath();
    ctx.moveTo(4.5, 11); ctx.lineTo(4.5, 7.2); ctx.lineTo(7.2, 4.5); ctx.lineTo(11, 4.5);
    ctx.stroke();

    ctx.strokeStyle = c2;
    ctx.beginPath();
    ctx.moveTo(21, 4.5); ctx.lineTo(24.8, 4.5); ctx.lineTo(27.5, 7.2); ctx.lineTo(27.5, 11);
    ctx.stroke();

    ctx.strokeStyle = c3;
    ctx.beginPath();
    ctx.moveTo(27.5, 21); ctx.lineTo(27.5, 24.8); ctx.lineTo(24.8, 27.5); ctx.lineTo(21, 27.5);
    ctx.stroke();

    ctx.strokeStyle = c2;
    ctx.beginPath();
    ctx.moveTo(11, 27.5); ctx.lineTo(7.2, 27.5); ctx.lineTo(4.5, 24.8); ctx.lineTo(4.5, 21);
    ctx.stroke();

    ctx.lineWidth = 2;
    ctx.strokeStyle = tick;
    ctx.beginPath();
    ctx.moveTo(16, 4.5); ctx.lineTo(16, 9);
    ctx.moveTo(16, 23); ctx.lineTo(16, 27.5);
    ctx.moveTo(4.5, 16); ctx.lineTo(9, 16);
    ctx.moveTo(23, 16); ctx.lineTo(27.5, 16);
    ctx.stroke();

    const reticleGrad = ctx.createLinearGradient(4, 4, 28, 28);
    reticleGrad.addColorStop(0, c1);
    reticleGrad.addColorStop(0.5, c2);
    reticleGrad.addColorStop(1, c3);
    ctx.fillStyle = reticleGrad;
    ctx.beginPath();
    ctx.arc(16, 16, 4.8, 0, Math.PI * 2);
    ctx.moveTo(17.8, 16);
    ctx.arc(16, 16, 1.8, 0, Math.PI * 2, true);
    ctx.fill('evenodd');
    ctx.restore();

    const textX = x0 + logoSize + gap;
    const midY = y0 + logoSize * 0.5 + 0.5;
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'left';

    ctx.font = '700 18px "Space Grotesk", "Roboto", sans-serif';
    const xW = Math.max(ctx.measureText('x').width, 6);
    const xGrad = ctx.createLinearGradient(textX, midY - 9, textX + xW, midY + 9);
    xGrad.addColorStop(0, c1);
    xGrad.addColorStop(0.5, c2);
    xGrad.addColorStop(1, c3);
    ctx.fillStyle = xGrad;
    ctx.fillText('x', textX, midY);

    ctx.font = '500 18px "Space Grotesk", "Roboto", sans-serif';
    ctx.fillStyle = ink;
    ctx.fillText('probe', textX + xW - 0.5, midY);

    ctx.restore();
  }

  // ── SCHEMATIC RENDERING ─────────────────────────────────────────────
  function isSchHotspotEnabled(hs) {
    return hs.k === 'c' ? !!state.schFilter.symbols : !!state.schFilter.wires;
  }

  const SCH_GRID_N = 32;
  function ensureSchPageIndex(pg) {
    if (!pg) return;
    const hsLen = pg.hotspots ? pg.hotspots.length : 0;
    const wLen = pg.wires ? pg.wires.length : 0;
    const pLen = pg.pins ? pg.pins.length : 0;
    const sig = `${hsLen}|${wLen}|${pLen}`;
    if (pg._schIdxSig === sig) return;
    pg._schIdxSig = sig;

    const wireByNet = new Map();
    const wireGrid = new Array(SCH_GRID_N * SCH_GRID_N);
    const wireLarge = [];
    if (pg.wires) {
      for (let wi = 0; wi < pg.wires.length; wi++) {
        const wObj = pg.wires[wi];
        let list = wireByNet.get(wObj.net);
        if (!list) { list = []; wireByNet.set(wObj.net, list); }
        list.push(wObj);
        const segs = wObj.segs || [];
        for (let si = 0; si < segs.length; si++) {
          const s = segs[si];
          const x0 = s[0] < s[2] ? s[0] : s[2];
          const x1 = s[0] > s[2] ? s[0] : s[2];
          const y0 = s[1] < s[3] ? s[1] : s[3];
          const y1 = s[1] > s[3] ? s[1] : s[3];
          let cx0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x0 * SCH_GRID_N)));
          let cx1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x1 * SCH_GRID_N)));
          let cy0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y0 * SCH_GRID_N)));
          let cy1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y1 * SCH_GRID_N)));
          const item = { net: wObj.net, s };
          if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) > 16) {
            wireLarge.push(item);
          } else {
            for (let cy = cy0; cy <= cy1; cy++) {
              const row = cy * SCH_GRID_N;
              for (let cx = cx0; cx <= cx1; cx++) {
                let cell = wireGrid[row + cx];
                if (!cell) { cell = []; wireGrid[row + cx] = cell; }
                cell.push(item);
              }
            }
          }
        }
      }
    }
    pg._wireByNet = wireByNet;
    pg._schWireGrid = wireGrid;
    pg._schWireLarge = wireLarge;

    const hsGrid = new Array(SCH_GRID_N * SCH_GRID_N);
    const hsLarge = [];
    if (pg.hotspots) {
      for (let hi = 0; hi < pg.hotspots.length; hi++) {
        const hs = pg.hotspots[hi];
        const [x0, y0, x1, y1] = hs.b;
        const cx0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x0 * SCH_GRID_N)));
        const cx1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x1 * SCH_GRID_N)));
        const cy0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y0 * SCH_GRID_N)));
        const cy1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y1 * SCH_GRID_N)));
        if ((cx1 - cx0 + 1) * (cy1 - cy0 + 1) > 25) {
          hsLarge.push(hs);
        } else {
          for (let cy = cy0; cy <= cy1; cy++) {
            const row = cy * SCH_GRID_N;
            for (let cx = cx0; cx <= cx1; cx++) {
              let cell = hsGrid[row + cx];
              if (!cell) { cell = []; hsGrid[row + cx] = cell; }
              cell.push(hs);
            }
          }
        }
      }
    }
    pg._schHsGrid = hsGrid;
    pg._schHsLarge = hsLarge;

    const pinById = new Map();
    const pinGrid = new Array(SCH_GRID_N * SCH_GRID_N);
    if (pg.pins) {
      for (let pi = 0; pi < pg.pins.length; pi++) {
        const pn = pg.pins[pi];
        pinById.set(`${pn.ref}.${pn.pin}`, pn);
        const x0 = pn.x < pn.bx ? pn.x : pn.bx;
        const x1 = pn.x > pn.bx ? pn.x : pn.bx;
        const y0 = pn.y < pn.by ? pn.y : pn.by;
        const y1 = pn.y > pn.by ? pn.y : pn.by;
        const cx0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x0 * SCH_GRID_N)));
        const cx1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(x1 * SCH_GRID_N)));
        const cy0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y0 * SCH_GRID_N)));
        const cy1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(y1 * SCH_GRID_N)));
        for (let cy = cy0; cy <= cy1; cy++) {
          const row = cy * SCH_GRID_N;
          for (let cx = cx0; cx <= cx1; cx++) {
            let cell = pinGrid[row + cx];
            if (!cell) { cell = []; pinGrid[row + cx] = cell; }
            cell.push(pn);
          }
        }
      }
    }
    pg._pinById = pinById;
    pg._schPinGrid = pinGrid;
  }

  function renderSchematic() {
    const dpr = window.devicePixelRatio || 1;
    const w = schCanvas.width / dpr;
    const h = schCanvas.height / dpr;
    schCtx.save();
    schCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    schCtx.fillStyle = cachedSurfaceBg;
    schCtx.fillRect(0, 0, w, h);

    const img = state.activeImg;
    const pg = CP_DATA?.schematic?.pages?.[state.pageIdx];
    if (!img || !pg) {
      if (CP_DATA && CP_DATA.schematic?.pages?.length) {
        schCtx.fillStyle = '#666';
        schCtx.font = '13px "Roboto", sans-serif';
        schCtx.fillText('Loading schematic sheet...', 20, 30);
      }
      drawCanvasWatermark(schCtx, w, h, false);
      schCtx.restore();
      return;
    }

    const nw = getImgW(img);
    const nh = getImgH(img);
    const camScale = state.schCam.scale;
    const camX = state.schCam.x;
    const camY = state.schCam.y;
    const iw = nw * camScale;
    const ih = nh * camScale;
    if (!iw || !ih) {
      drawCanvasWatermark(schCtx, w, h, false);
      schCtx.restore();
      return;
    }

    // Viewport-clipped 9-arg drawImage so deep zoom only resamples visible pixels
    const vx0 = Math.max(0, camX);
    const vy0 = Math.max(0, camY);
    const vx1 = Math.min(w, camX + iw);
    const vy1 = Math.min(h, camY + ih);
    const pdfRt = CP_DATA?.schematic?._pdfRuntime;
    schCtx.imageSmoothingEnabled = true;
    try { schCtx.imageSmoothingQuality = 'high'; } catch (_) {}
    if (vx1 > vx0 && vy1 > vy0) {
      const sx = Math.max(0, (vx0 - camX) / camScale);
      const sy = Math.max(0, (vy0 - camY) / camScale);
      const sx2 = Math.min(nw, (vx1 - camX) / camScale);
      const sy2 = Math.min(nh, (vy1 - camY) / camScale);
      const sw = sx2 - sx;
      const sh = sy2 - sy;
      if (sw > 0 && sh > 0) {
        schCtx.drawImage(
          img,
          sx, sy, sw, sh,
          camX + sx * camScale,
          camY + sy * camScale,
          sw * camScale,
          sh * camScale
        );
      }

      // Draw native-resolution vector/PDF viewport tile over base image when available
      if (schHiResTile && schHiResTile.img && schHiResTile.pageNum === pg.page && schHiResTile.runtime === pdfRt) {
        const dx = camX + schHiResTile.u0 * iw;
        const dy = camY + schHiResTile.v0 * ih;
        const dw = (schHiResTile.u1 - schHiResTile.u0) * iw;
        const dh = (schHiResTile.v1 - schHiResTile.v0) * ih;
        if (dx + dw > 0 && dy + dh > 0 && dx < w && dy < h && dw > 0 && dh > 0) {
          schCtx.drawImage(schHiResTile.img, 0, 0, schHiResTile.width, schHiResTile.height, dx, dy, dw, dh);
        }
      }

      // Request on-demand native-quality viewport render whenever screen resolution exceeds base bitmap
      if (pdfRt && typeof pdfRt.renderViewport === 'function') {
        const effRatio = camScale * dpr;
        if (effRatio > 1.05) {
          const visU0 = Math.max(0, (vx0 - camX) / iw);
          const visV0 = Math.max(0, (vy0 - camY) / ih);
          const visU1 = Math.min(1, (vx1 - camX) / iw);
          const visV1 = Math.min(1, (vy1 - camY) / ih);
          const targetFullW = iw * dpr;
          const targetFullH = ih * dpr;
          const eps = 1e-4;
          const tileRefW = schHiResTile ? (schHiResTile.clamped ? schHiResTile.reqFullW : schHiResTile.fullW) : 0;
          const tileCovers = Boolean(
            schHiResTile &&
            schHiResTile.pageNum === pg.page &&
            schHiResTile.runtime === pdfRt &&
            schHiResTile.u0 <= visU0 + eps &&
            schHiResTile.v0 <= visV0 + eps &&
            schHiResTile.u1 >= visU1 - eps &&
            schHiResTile.v1 >= visV1 - eps &&
            tileRefW >= targetFullW * 0.88 &&
            tileRefW <= targetFullW * 1.25
          );
          if (!tileCovers) {
            const visPxW = (visU1 - visU0) * targetFullW;
            const visPxH = (visV1 - visV0) * targetFullH;
            const maxOverscanRatio = (visPxW > 0 && visPxH > 0)
              ? Math.max(0, Math.min(0.18, (3840 / Math.max(visPxW, visPxH) - 1) * 0.5))
              : 0;
            const padU = (visU1 - visU0) * maxOverscanRatio;
            const padV = (visV1 - visV0) * maxOverscanRatio;
            const reqU0 = Math.max(0, visU0 - padU);
            const reqV0 = Math.max(0, visV0 - padV);
            const reqU1 = Math.min(1, visU1 + padU);
            const reqV1 = Math.min(1, visV1 + padV);
            const reqKey = `${pg.page}|${Math.round(reqU0 * 2000)}|${Math.round(reqV0 * 2000)}|${Math.round(reqU1 * 2000)}|${Math.round(reqV1 * 2000)}|${Math.round(targetFullW)}`;
            if (reqKey !== schHiResPendingKey) {
              schHiResPendingKey = reqKey;
              if (schHiResTimer) clearTimeout(schHiResTimer);
              const mySeq = ++schHiResSeq;
              const myPageNum = pg.page;
              const myRt = pdfRt;
              schHiResTimer = setTimeout(() => {
                schHiResTimer = 0;
                if (mySeq !== schHiResSeq || CP_DATA?.schematic?._pdfRuntime !== myRt) return;
                myRt.renderViewport(myPageNum, reqU0, reqV0, reqU1, reqV1, targetFullW, targetFullH).then((tile) => {
                  if (!tile || !tile.img) return;
                  const curPg = CP_DATA?.schematic?.pages?.[state.pageIdx];
                  if (mySeq !== schHiResSeq || CP_DATA?.schematic?._pdfRuntime !== myRt || !curPg || curPg.page !== myPageNum) {
                    disposeSchHiResTile(tile);
                    return;
                  }
                  tile.runtime = myRt;
                  tile.reqFullW = targetFullW;
                  tile.clamped = tile.fullW < targetFullW * 0.98;
                  disposeSchHiResTile(schHiResTile);
                  schHiResTile = tile;
                  scheduleRenderSch();
                }).catch(() => {});
              }, 85);
            }
          }
        } else if (effRatio <= 1.02 && schHiResTile) {
          clearSchHiResTile();
        }
      }
    }

    ensureSchPageIndex(pg);

    const selComps = getSelectedCompSet();
    const selNets = getSelectedNetNameSet();
    const selPins = getSelectedPinSet();
    const hovNet = (state.hoverSch && state.hoverSch.k === 'n')
      ? state.hoverSch.id
      : (state.hoverSch && state.hoverSch.k === 'p' && state.hoverSch.net ? state.hoverSch.net : null);

    // 1. Highlighted / hovered drawn schematic wire traces (O(1) lookup by net)
    if (pg._wireByNet && state.schFilter.wires && (selNets.size > 0 || hovNet)) {
      const drawNetWires = (netName, isSel) => {
        const wObjs = pg._wireByNet.get(netName);
        if (!wObjs) return;
        schCtx.save();
        schCtx.lineCap = 'round';
        schCtx.lineJoin = 'round';
        if (isSel) {
          schCtx.strokeStyle = '#00B8D9';
          schCtx.lineWidth = Math.max(3.4, 2.2 * camScale);
          schCtx.shadowColor = 'rgba(0, 184, 217, 0.75)';
          schCtx.shadowBlur = 7;
        } else {
          schCtx.strokeStyle = 'rgba(14, 165, 233, 0.85)';
          schCtx.lineWidth = Math.max(2.6, 1.7 * camScale);
        }
        schCtx.beginPath();
        for (const wObj of wObjs) {
          for (const s of wObj.segs) {
            const sx1 = camX + s[0] * iw;
            const sy1 = camY + s[1] * ih;
            const sx2 = camX + s[2] * iw;
            const sy2 = camY + s[3] * ih;
            if ((sx1 < -20 && sx2 < -20) || (sx1 > w + 20 && sx2 > w + 20) || (sy1 < -20 && sy2 < -20) || (sy1 > h + 20 && sy2 > h + 20)) continue;
            schCtx.moveTo(sx1, sy1);
            schCtx.lineTo(sx2, sy2);
          }
        }
        schCtx.stroke();
        schCtx.restore();
      };
      for (const n of selNets) drawNetWires(n, true);
      if (hovNet && !selNets.has(hovNet)) drawNetWires(hovNet, false);
    }

    // 2. Text hotspots (batched unselected fills + selected/hovered highlights on top)
    const showSymHs = !!state.schFilter.symbols;
    const showWireHs = !!state.schFilter.wires;
    const hovHsK = state.hoverSch ? state.hoverSch.k : null;
    const hovHsId = state.hoverSch ? state.hoverSch.id : null;
    const specialHs = [];

    if (showSymHs) {
      schCtx.fillStyle = 'rgba(234, 88, 12, 0.06)';
      for (const hs of pg.hotspots) {
        if (hs.k !== 'c') continue;
        const [x0, y0, x1, y1] = hs.b;
        const rx = camX + x0 * iw;
        const ry = camY + y0 * ih;
        const rw = (x1 - x0) * iw;
        const rh = (y1 - y0) * ih;
        if (rx + rw < 0 || ry + rh < 0 || rx > w || ry > h) continue;
        if (selComps.has(hs.id) || (hovHsK === 'c' && hovHsId === hs.id)) {
          specialHs.push(hs);
        } else if (rw >= 1 || rh >= 1) {
          schCtx.fillRect(rx, ry, rw, rh);
        }
      }
    } else if (selComps.size > 0 || hovHsK === 'c') {
      for (const hs of pg.hotspots) {
        if (hs.k !== 'c') continue;
        if (selComps.has(hs.id) || (hovHsK === 'c' && hovHsId === hs.id)) specialHs.push(hs);
      }
    }

    if (showWireHs) {
      schCtx.fillStyle = 'rgba(14, 165, 233, 0.06)';
      for (const hs of pg.hotspots) {
        if (hs.k === 'c') continue;
        const [x0, y0, x1, y1] = hs.b;
        const rx = camX + x0 * iw;
        const ry = camY + y0 * ih;
        const rw = (x1 - x0) * iw;
        const rh = (y1 - y0) * ih;
        if (rx + rw < 0 || ry + rh < 0 || rx > w || ry > h) continue;
        if (selNets.has(hs.id) || (hovHsK === hs.k && hovHsId === hs.id)) {
          specialHs.push(hs);
        } else if (rw >= 1 || rh >= 1) {
          schCtx.fillRect(rx, ry, rw, rh);
        }
      }
    } else if (selNets.size > 0 || (hovHsK && hovHsK !== 'c')) {
      for (const hs of pg.hotspots) {
        if (hs.k === 'c') continue;
        if (selNets.has(hs.id) || (hovHsK === hs.k && hovHsId === hs.id)) specialHs.push(hs);
      }
    }

    for (const hs of specialHs) {
      const [x0, y0, x1, y1] = hs.b;
      const rx = camX + x0 * iw;
      const ry = camY + y0 * ih;
      const rw = (x1 - x0) * iw;
      const rh = (y1 - y0) * ih;
      if (rx + rw < 0 || ry + rh < 0 || rx > w || ry > h) continue;
      const isComp = hs.k === 'c';
      const isSel = isComp ? selComps.has(hs.id) : selNets.has(hs.id);
      if (isSel) {
        schCtx.fillStyle = isComp ? 'rgba(255, 196, 0, 0.38)' : 'rgba(0, 229, 255, 0.35)';
        schCtx.strokeStyle = isComp ? '#D97706' : '#0284C7';
        schCtx.lineWidth = 2.5;
        schCtx.fillRect(rx - 2, ry - 2, rw + 4, rh + 4);
        schCtx.strokeRect(rx - 2, ry - 2, rw + 4, rh + 4);
      } else {
        schCtx.fillStyle = isComp ? 'rgba(234, 88, 12, 0.24)' : 'rgba(14, 165, 233, 0.24)';
        schCtx.strokeStyle = isComp ? '#EA580C' : '#0284C7';
        schCtx.lineWidth = 1.6;
        schCtx.fillRect(rx - 1, ry - 1, rw + 2, rh + 2);
        schCtx.strokeRect(rx - 1, ry - 1, rw + 2, rh + 2);
      }
    }

    // 3. Component pins (O(1) lookup for selected / hovered pins only)
    const hovPinId = (state.hoverSch && state.hoverSch.k === 'p') ? state.hoverSch.id : null;
    if (pg._pinById && state.schFilter.symbols && (selPins.size > 0 || hovPinId)) {
      const drawPinOverlay = (pn, isSel) => {
        if (!pn) return;
        const tx = camX + pn.x * iw;
        const ty = camY + pn.y * ih;
        const bx = camX + pn.bx * iw;
        const by = camY + pn.by * ih;
        if (Math.max(tx, bx) < -24 || Math.min(tx, bx) > w + 24 || Math.max(ty, by) < -24 || Math.min(ty, by) > h + 24) return;
        schCtx.save();
        schCtx.lineCap = 'round';
        if (Math.hypot(tx - bx, ty - by) > 1.5) {
          schCtx.strokeStyle = isSel ? '#EC4899' : '#F59E0B';
          schCtx.lineWidth = isSel ? 4.2 : 3.0;
          if (isSel) { schCtx.shadowColor = 'rgba(236, 72, 153, 0.75)'; schCtx.shadowBlur = 8; }
          schCtx.beginPath();
          schCtx.moveTo(bx, by);
          schCtx.lineTo(tx, ty);
          schCtx.stroke();
        }
        const r = isSel ? 6.5 : 4.5;
        schCtx.fillStyle = isSel ? 'rgba(236, 72, 153, 0.28)' : 'rgba(245, 158, 11, 0.28)';
        schCtx.strokeStyle = isSel ? '#DB2777' : '#D97706';
        schCtx.lineWidth = isSel ? 2.2 : 1.6;
        schCtx.beginPath();
        schCtx.arc(tx, ty, r, 0, Math.PI * 2);
        schCtx.fill();
        schCtx.stroke();
        schCtx.restore();
      };
      for (const pid of selPins) drawPinOverlay(pg._pinById.get(pid), true);
      if (hovPinId && !selPins.has(hovPinId)) drawPinOverlay(pg._pinById.get(hovPinId), false);
    }
    drawCanvasWatermark(schCtx, w, h, false);
    schCtx.restore();
  }

  // ── PCB RENDERING (OVERVIEW BITMAPS + PROGRESSIVE HI-RES CACHE) ─────
  let ovGeom = { xMin: 0, yMin: 0, xMax: 10, yMax: 10, spanX: 10, spanY: 10, scale: 1, w: 64, h: 64 };
  const pcbOvComposite = document.createElement('canvas');
  const pcbOvCompCtx = pcbOvComposite.getContext('2d', { alpha: false });
  let pcbOvCompKey = '';
  let ovProgressVersion = 0;
  let ovCompositeDirty = true;
  let ovRafId = 0;

  let compOvTop = null;
  let compOvBot = null;
  let compOvTopCursor = null;
  let compOvBotCursor = null;
  let compOvTopDone = false;
  let compOvBotDone = false;

  const pcbHiResCanvas = document.createElement('canvas');
  const pcbHiResStaging = document.createElement('canvas');
  const pcbHiResStagingCtx = pcbHiResStaging.getContext('2d', { alpha: false });
  const PCB_CACHE_OVERSCAN = 1.35;
  const PCB_CACHE_MAX_PX = 2560;
  const pcbCacheState = {
    valid: false,
    key: '',
    camX: 0,
    camY: 0,
    camScale: 1,
    dpr: 1,
    w: 0,
    h: 0,
    cw: 0,
    ch: 0,
    padX: 0,
    padY: 0,
    flip: false,
  };
  let pcbHiResJob = null;
  let hiResRafId = 0;

  function abortHiResJob() {
    if (hiResRafId) { cancelAnimationFrame(hiResRafId); hiResRafId = 0; }
    pcbHiResJob = null;
  }

  function releaseOverviewCanvases() {
    if (ovRafId) { cancelAnimationFrame(ovRafId); ovRafId = 0; }
    abortHiResJob();
    if (CP_DATA?.pcb?.layers) {
      for (const lyr of CP_DATA.pcb.layers) {
        if (lyr._ovCanvas) { lyr._ovCanvas.width = 0; lyr._ovCanvas.height = 0; }
        lyr._ovCanvas = null;
        lyr._ovKey = '';
        lyr._ovDone = false;
        lyr._ovCursor = null;
      }
    }
    if (compOvTop) { compOvTop.width = 0; compOvTop.height = 0; compOvTop = null; }
    if (compOvBot) { compOvBot.width = 0; compOvBot.height = 0; compOvBot = null; }
    compOvTopCursor = null;
    compOvBotCursor = null;
    compOvTopDone = false;
    compOvBotDone = false;
    pcbOvComposite.width = 0;
    pcbOvComposite.height = 0;
    pcbOvCompKey = '';
    ovCompositeDirty = true;
    pcbHiResCanvas.width = 0;
    pcbHiResCanvas.height = 0;
    pcbHiResStaging.width = 0;
    pcbHiResStaging.height = 0;
    pcbCacheState.valid = false;
  }

  function initPcbOverviewGeometry() {
    if (!CP_DATA?.pcb) return;
    const layers = CP_DATA.pcb.layers || [];
    const ovMaxDim = layers.length > 20 ? 1024 : 1536;
    const bbox = CP_DATA.pcb.bbox || [0, 0, 10, 10];
    const bw = Math.max(bbox[2] - bbox[0], 1);
    const bh = Math.max(bbox[3] - bbox[1], 1);
    const padMm = Math.max(bw, bh) * 0.025;
    const xMin = bbox[0] - padMm;
    const yMin = bbox[1] - padMm;
    const xMax = bbox[2] + padMm;
    const yMax = bbox[3] + padMm;
    const spanX = xMax - xMin;
    const spanY = yMax - yMin;
    const scale = ovMaxDim / Math.max(spanX, spanY);
    const w = Math.max(64, Math.round(spanX * scale));
    const h = Math.max(64, Math.round(spanY * scale));
    ovGeom = { xMin, yMin, xMax, yMax, spanX, spanY, scale, w, h };
    pcbOvComposite.width = w;
    pcbOvComposite.height = h;
    pcbOvCompKey = '';
    ovCompositeDirty = true;
    ovProgressVersion++;
  }

  function setBoardOverviewTransform(ctx, geom) {
    ctx.setTransform(geom.scale, 0, 0, -geom.scale, -geom.xMin * geom.scale, geom.yMax * geom.scale);
  }

  function invalidatePcbCache() {
    pcbCacheState.valid = false;
    ovCompositeDirty = true;
    abortHiResJob();
  }

  function computeOvObjKey() {
    const hasHidden = state.hiddenNets.size > 0 || state.hiddenClasses.size > 0;
    return [
      state.objects.zones ? state.objects.zonesAlpha : 0,
      state.objects.tracks ? state.objects.tracksAlpha : 0,
      state.objects.pads ? state.objects.padsAlpha : 0,
      state.objects.vias ? state.objects.viasAlpha : 0,
      hasHidden ? netVisVersion : 0,
    ].join('|');
  }

  function drawWorldPadsRange(ctx, pads, startIdx, endIdx, scale, isDrill, isViaBatch, wxMin, wyMin, wxMax, wyMax, skipSelSet) {
    if (!pads || startIdx >= endIdx) return endIdx;
    const minWorld = 1.0 / scale;
    const subPxWorld = 0.35 / scale;
    const simplePx = 1.8 / scale;
    const oblongRectPx = 3.5 / scale;
    const hasCull = wxMin !== undefined;
    const hasFilter = skipSelSet && skipSelSet.size > 0;
    const DEG2RAD = Math.PI / 180;

    let hasCircles = false, hasRotRects = false, hasRings = false, hasDrillHoles = false;
    const circleList = [], rotRectList = [], ringList = [], oblongList = [], viaHoleList = [];

    for (let i = startIdx; i < endIdx; i++) {
      const p = pads[i];
      const nidx = p[6];
      if (!isNetVisibleFast(nidx)) continue;
      if (hasFilter && skipSelSet.has(nidx)) continue;
      const px = p[0], py = p[1], st = p[2], pw = p[3], ph = p[4], rotDeg = p[5];
      if (hasCull) {
        const hwMax = (pw > ph ? pw : ph) * 0.5;
        if (px + hwMax < wxMin || px - hwMax > wxMax || py + hwMax < wyMin || py - hwMax > wyMax) continue;
      }
      if (pw < subPxWorld && ph < subPxWorld) continue;
      const ww = pw > minWorld ? pw : minWorld;
      const wh = ph > minWorld ? ph : minWorld;
      if (ww <= simplePx && wh <= simplePx) {
        ctx.fillRect(px - ww * 0.5, py - wh * 0.5, ww, wh);
        continue;
      }
      if (st === 0) {
        hasCircles = true;
        circleList.push(px, py, ww * 0.5);
        if (isViaBatch && !isDrill && ww * scale >= 4.5) {
          hasDrillHoles = true;
          const holeR = pw * 0.22 > minWorld ? pw * 0.22 : minWorld;
          viaHoleList.push(px, py, holeR);
        }
      } else if (st === 1 || (ww <= oblongRectPx && wh <= oblongRectPx)) {
        const absR = Math.abs(rotDeg % 180);
        if (absR < 0.05 || Math.abs(absR - 180) < 0.05) {
          ctx.fillRect(px - ww * 0.5, py - wh * 0.5, ww, wh);
        } else if (Math.abs(absR - 90) < 0.05) {
          ctx.fillRect(px - wh * 0.5, py - ww * 0.5, wh, ww);
        } else {
          hasRotRects = true;
          rotRectList.push(px, py, ww * 0.5, wh * 0.5, -rotDeg * DEG2RAD);
        }
      } else if (st === 3) {
        hasRings = true;
        const innerR = ph * 0.5;
        const outerR = Math.max(ww * 0.5, innerR + 0.8 / scale);
        ringList.push(px, py, outerR, innerR);
      } else {
        oblongList.push(p);
      }
    }

    if (hasCircles) {
      ctx.beginPath();
      for (let i = 0; i < circleList.length; i += 3) {
        const x = circleList[i], y = circleList[i + 1], r = circleList[i + 2];
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, Math.PI * 2);
      }
      ctx.fill();
    }
    if (hasRotRects) {
      ctx.beginPath();
      for (let i = 0; i < rotRectList.length; i += 5) {
        const px = rotRectList[i], py = rotRectList[i + 1];
        const hw = rotRectList[i + 2], hh = rotRectList[i + 3], ang = rotRectList[i + 4];
        const ca = Math.cos(ang), sa = Math.sin(ang);
        const ux = hw * ca, uy = hw * sa, vx = -hh * sa, vy = hh * ca;
        ctx.moveTo(px - ux - vx, py - uy - vy);
        ctx.lineTo(px + ux - vx, py + uy - vy);
        ctx.lineTo(px + ux + vx, py + uy + vy);
        ctx.lineTo(px - ux + vx, py - uy + vy);
        ctx.closePath();
      }
      ctx.fill();
    }
    if (hasRings) {
      const innerMin = 0.2 / scale;
      ctx.beginPath();
      for (let i = 0; i < ringList.length; i += 4) {
        const px = ringList[i], py = ringList[i + 1];
        const outerR = ringList[i + 2], innerR = ringList[i + 3];
        ctx.moveTo(px + outerR, py);
        ctx.arc(px, py, outerR, 0, Math.PI * 2, false);
        if (innerR > innerMin) {
          ctx.moveTo(px + innerR, py);
          ctx.arc(px, py, innerR, 0, Math.PI * 2, true);
        }
      }
      ctx.fill('evenodd');
    }
    for (let i = 0; i < oblongList.length; i++) {
      const p = oblongList[i];
      const ww = p[3] > minWorld ? p[3] : minWorld;
      const wh = p[4] > minWorld ? p[4] : minWorld;
      const r = (ww < wh ? ww : wh) * 0.5;
      ctx.save();
      ctx.translate(p[0], p[1]);
      if (p[5]) ctx.rotate(-p[5] * DEG2RAD);
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(-ww * 0.5, -wh * 0.5, ww, wh, r);
      else ctx.rect(-ww * 0.5, -wh * 0.5, ww, wh);
      ctx.fill();
      ctx.restore();
    }
    if (hasDrillHoles) {
      const prevFill = ctx.fillStyle;
      ctx.fillStyle = '#0D1117';
      ctx.beginPath();
      for (let i = 0; i < viaHoleList.length; i += 3) {
        const x = viaHoleList[i], y = viaHoleList[i + 1], r = viaHoleList[i + 2];
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, Math.PI * 2);
      }
      ctx.fill();
      ctx.fillStyle = prevFill;
    }
    return endIdx;
  }

  function drawPadSliceWorld(ctx, pads, startIdx, maxItems, scale, isDrill, isViaBatch) {
    return drawWorldPadsRange(ctx, pads, startIdx, Math.min(pads.length, startIdx + maxItems), scale, isDrill, isViaBatch);
  }

  function stepLayerOverviewSlice(lyr, ovObjKey, tStart, budgetMs) {
    if (lyr._ovKey !== ovObjKey || !lyr._ovCanvas) {
      if (!lyr._ovCanvas) lyr._ovCanvas = document.createElement('canvas');
      if (lyr._ovCanvas.width !== ovGeom.w) lyr._ovCanvas.width = ovGeom.w;
      if (lyr._ovCanvas.height !== ovGeom.h) lyr._ovCanvas.height = ovGeom.h;
      const octx = lyr._ovCanvas.getContext('2d');
      octx.setTransform(1, 0, 0, 1, 0, 0);
      octx.clearRect(0, 0, ovGeom.w, ovGeom.h);
      lyr._ovKey = ovObjKey;
      lyr._ovDone = false;
      lyr._ovCursor = { phase: 0, sIdx: 0, vIdx: 0, bIdx: 0, lIdx: 0, aIdx: 0, pIdx: 0, viaIdx: 0 };
    }
    if (lyr._ovDone) return true;

    const ctx = lyr._ovCanvas.getContext('2d');
    const scale = ovGeom.scale;
    const isDrill = lyr.group === 'drill';
    const subPxPoly = 0.4 / scale;
    const subPxLine = 0.35 / scale;
    const minLineWorld = 0.8 / scale;
    const cur = lyr._ovCursor;

    ctx.save();
    setBoardOverviewTransform(ctx, ovGeom);

    // Phase 0: Simple polygons (batched 512 per fill)
    if (cur.phase === 0) {
      if (state.objects.zones && lyr._simplePolys && lyr._simplePolys.length) {
        ctx.globalAlpha = Math.min(1, 0.55 * state.objects.zonesAlpha);
        ctx.fillStyle = lyr.color;
        const sPolys = lyr._simplePolys;
        while (cur.sIdx < sPolys.length) {
          ctx.beginPath();
          let count = 0;
          while (cur.sIdx < sPolys.length && count < 512) {
            const poly = sPolys[cur.sIdx++];
            if (!isNetVisibleFast(poly.n)) continue;
            if (poly._bw < subPxPoly && poly._bh < subPxPoly) continue;
            const pts = poly.c[0].pts;
            if (!pts || pts.length < 3) continue;
            ctx.moveTo(pts[0][0], pts[0][1]);
            for (let k = 1; k < pts.length; k++) ctx.lineTo(pts[k][0], pts[k][1]);
            ctx.closePath();
            count++;
          }
          if (count > 0) ctx.fill();
          if (performance.now() - tStart >= budgetMs) {
            ctx.restore();
            return false;
          }
        }
      }
      cur.phase = 1;
    }

    // Phase 1: Void polygons (multi-contour evenodd, time-sliced every 8)
    if (cur.phase === 1) {
      if (state.objects.zones && lyr._voidPolys && lyr._voidPolys.length) {
        ctx.globalAlpha = Math.min(1, 0.55 * state.objects.zonesAlpha);
        ctx.fillStyle = lyr.color;
        const vPolys = lyr._voidPolys;
        let stepCount = 0;
        while (cur.vIdx < vPolys.length) {
          const poly = vPolys[cur.vIdx++];
          if (!isNetVisibleFast(poly.n)) continue;
          if (poly._bw < subPxPoly && poly._bh < subPxPoly) continue;
          fillWorldPoly(ctx, poly);
          stepCount++;
          if ((stepCount & 7) === 0 && performance.now() - tStart >= budgetMs) {
            ctx.restore();
            return false;
          }
        }
      }
      cur.phase = 2;
    }

    // Phase 2: Lines (width-bucketed, chunked at 1024 segs)
    if (cur.phase === 2) {
      if (state.objects.tracks && lyr._lineBuckets && lyr._lineBuckets.length) {
        ctx.globalAlpha = state.objects.tracksAlpha;
        ctx.strokeStyle = lyr.color;
        ctx.lineCap = 'round';
        while (cur.bIdx < lyr._lineBuckets.length) {
          const bucket = lyr._lineBuckets[cur.bIdx];
          const bw = bucket.w;
          const segs = bucket.segs;
          ctx.lineWidth = bw > minLineWorld ? bw : minLineWorld;
          while (cur.lIdx < segs.length) {
            const endIdx = Math.min(segs.length, cur.lIdx + 1024);
            ctx.beginPath();
            let count = 0;
            for (let k = cur.lIdx; k < endIdx; k++) {
              const seg = segs[k];
              if (!isNetVisibleFast(seg[5])) continue;
              if (Math.abs(seg[2] - seg[0]) < subPxLine && Math.abs(seg[3] - seg[1]) < subPxLine && bw < subPxLine) continue;
              ctx.moveTo(seg[0], seg[1]);
              ctx.lineTo(seg[2], seg[3]);
              count++;
            }
            if (count > 0) ctx.stroke();
            cur.lIdx = endIdx;
            if (performance.now() - tStart >= budgetMs) {
              ctx.restore();
              return false;
            }
          }
          cur.bIdx++;
          cur.lIdx = 0;
        }
      }
      cur.phase = 3;
    }

    // Phase 3: Arcs
    if (cur.phase === 3) {
      if (state.objects.tracks && lyr.arcs && lyr.arcs.length) {
        ctx.globalAlpha = state.objects.tracksAlpha;
        ctx.strokeStyle = lyr.color;
        ctx.lineCap = 'round';
        const arcs = lyr.arcs;
        const metas = lyr._arcMeta;
        let stepCount = 0;
        while (cur.aIdx < arcs.length) {
          const ai = cur.aIdx++;
          const arc = arcs[ai];
          if (!isNetVisibleFast(arc[8])) continue;
          const m = metas[ai];
          if (m.r * scale < 0.2) continue;
          ctx.lineWidth = arc[7] > minLineWorld ? arc[7] : minLineWorld;
          ctx.beginPath();
          ctx.arc(arc[4], arc[5], m.r, m.sa, m.ea, m.acw);
          ctx.stroke();
          stepCount++;
          if ((stepCount & 255) === 0 && performance.now() - tStart >= budgetMs) {
            ctx.restore();
            return false;
          }
        }
      }
      cur.phase = 4;
    }

    // Phase 4: Non-via Pads (chunked 1024)
    if (cur.phase === 4) {
      if (!isDrill && state.objects.pads && lyr._nonViaPads && lyr._nonViaPads.length) {
        ctx.globalAlpha = state.objects.padsAlpha;
        ctx.fillStyle = lyr.color;
        while (cur.pIdx < lyr._nonViaPads.length) {
          cur.pIdx = drawPadSliceWorld(ctx, lyr._nonViaPads, cur.pIdx, 1024, scale, false, false);
          if (performance.now() - tStart >= budgetMs) {
            ctx.restore();
            return false;
          }
        }
      }
      cur.phase = 5;
    }

    // Phase 5: Vias (chunked 1024)
    if (cur.phase === 5) {
      if (state.objects.vias && lyr._vias && lyr._vias.length) {
        ctx.globalAlpha = state.objects.viasAlpha;
        ctx.fillStyle = lyr.color;
        while (cur.viaIdx < lyr._vias.length) {
          cur.viaIdx = drawPadSliceWorld(ctx, lyr._vias, cur.viaIdx, 1024, scale, isDrill, true);
          if (performance.now() - tStart >= budgetMs) {
            ctx.restore();
            return false;
          }
        }
      }
      cur.phase = 6;
    }

    ctx.restore();
    lyr._ovDone = true;
    return true;
  }

  function stepCompOverviewSlice(side, tStart, budgetMs) {
    const isTop = side === 'top';
    let cv = isTop ? compOvTop : compOvBot;
    let cur = isTop ? compOvTopCursor : compOvBotCursor;
    if (!cv || cv.width !== ovGeom.w || cv.height !== ovGeom.h || !cur) {
      if (!cv) cv = document.createElement('canvas');
      cv.width = ovGeom.w;
      cv.height = ovGeom.h;
      const cctx = cv.getContext('2d');
      cctx.setTransform(1, 0, 0, 1, 0, 0);
      cctx.clearRect(0, 0, ovGeom.w, ovGeom.h);
      cur = { idx: 0 };
      if (isTop) { compOvTop = cv; compOvTopCursor = cur; compOvTopDone = false; }
      else { compOvBot = cv; compOvBotCursor = cur; compOvBotDone = false; }
    }
    if ((isTop && compOvTopDone) || (!isTop && compOvBotDone)) return true;

    const comps = CP_DATA?.pcb?.components || [];
    const ctx = cv.getContext('2d');
    ctx.save();
    setBoardOverviewTransform(ctx, ovGeom);
    ctx.strokeStyle = isTop ? 'rgba(251, 191, 36, 0.72)' : 'rgba(96, 165, 250, 0.72)';
    ctx.lineWidth = 1.05 / ovGeom.scale;

    while (cur.idx < comps.length) {
      ctx.beginPath();
      let count = 0;
      while (cur.idx < comps.length && count < 512) {
        const c = comps[cur.idx++];
        if (c.side !== side) continue;
        const pts = c.poly;
        if (!pts || pts.length < 3) continue;
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let k = 1; k < pts.length; k++) ctx.lineTo(pts[k][0], pts[k][1]);
        ctx.closePath();
        count++;
      }
      if (count > 0) ctx.stroke();
      if (performance.now() - tStart >= budgetMs) {
        ctx.restore();
        return false;
      }
    }

    ctx.restore();
    if (isTop) compOvTopDone = true;
    else compOvBotDone = true;
    return true;
  }

  function getOrderedVisibleLayers() {
    const allLayers = CP_DATA?.pcb?.layers || [];
    const drawLayers = [];
    for (const l of allLayers) {
      if (state.layerVis[l.name] === false) continue;
      if (state.dimMode === 'hide' && l.name !== state.activeLayer) continue;
      if (l.name !== state.activeLayer) drawLayers.push(l);
    }
    const activeObj = layerByName[state.activeLayer];
    if (activeObj && state.layerVis[activeObj.name] !== false) drawLayers.push(activeObj);
    return drawLayers;
  }

  function hasPendingOverviewWork() {
    if (!CP_DATA?.pcb) return false;
    const ovObjKey = computeOvObjKey();
    const visLayers = getOrderedVisibleLayers();
    for (const lyr of visLayers) {
      if (!lyr._ovDone || lyr._ovKey !== ovObjKey) return true;
    }
    const compVis = getCompVisibility();
    if (compVis.top && !compOvTopDone) return true;
    if (compVis.bot && !compOvBotDone) return true;
    return false;
  }

  function ensureOverviewPump() {
    if (!ovRafId && hasPendingOverviewWork()) {
      ovRafId = requestAnimationFrame(pumpOverviewBuild);
    }
  }

  function pumpOverviewBuild() {
    ovRafId = 0;
    if (!CP_DATA?.pcb) return;
    if (pcbInteracting) {
      ovRafId = requestAnimationFrame(pumpOverviewBuild);
      return;
    }
    const tStart = performance.now();
    const budgetMs = 8.0;
    const ovObjKey = computeOvObjKey();
    const visLayers = getOrderedVisibleLayers();
    // Active layer first so user immediately sees primary copper layer
    const activeObj = layerByName[state.activeLayer];
    const workQueue = [];
    if (activeObj && visLayers.includes(activeObj)) workQueue.push(activeObj);
    for (const l of visLayers) {
      if (l !== activeObj) workQueue.push(l);
    }

    let madeProgress = false;
    for (const lyr of workQueue) {
      if (!lyr._ovDone || lyr._ovKey !== ovObjKey) {
        const done = stepLayerOverviewSlice(lyr, ovObjKey, tStart, budgetMs);
        madeProgress = true;
        if (!done || performance.now() - tStart >= budgetMs) break;
      }
    }

    if (performance.now() - tStart < budgetMs) {
      const compVis = getCompVisibility();
      if (compVis.top && !compOvTopDone) {
        stepCompOverviewSlice('top', tStart, budgetMs);
        madeProgress = true;
      }
      if (performance.now() - tStart < budgetMs && compVis.bot && !compOvBotDone) {
        stepCompOverviewSlice('bot', tStart, budgetMs);
        madeProgress = true;
      }
    }

    if (madeProgress) {
      ovProgressVersion++;
      ovCompositeDirty = true;
      scheduleRenderPcb();
    }
    if (hasPendingOverviewWork()) {
      ovRafId = requestAnimationFrame(pumpOverviewBuild);
    }
  }

  function ensurePcbOvComposite(drawLayers, hasNetSel, compVis) {
    const edgeName = getEdgeLayerName();
    const edgeVis = state.layerVis[edgeName] !== false;
    const compKeyParts = [
      state.activeLayer,
      state.dimMode,
      state.netColorMode,
      hasNetSel ? '1' : '0',
      edgeVis ? '1' : '0',
      state.objects.filledShapes ? state.objects.filledShapesAlpha : '0',
      compVis.top ? '1' : '0',
      compVis.bot ? '1' : '0',
      ovProgressVersion,
    ];
    for (let i = 0; i < drawLayers.length; i++) compKeyParts.push(drawLayers[i].name);
    const compKey = compKeyParts.join('|');
    if (!ovCompositeDirty && pcbOvCompKey === compKey && pcbOvComposite.width === ovGeom.w && pcbOvComposite.height === ovGeom.h) {
      return;
    }
    if (pcbOvComposite.width !== ovGeom.w) pcbOvComposite.width = ovGeom.w;
    if (pcbOvComposite.height !== ovGeom.h) pcbOvComposite.height = ovGeom.h;

    const ctx = pcbOvCompCtx;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#0D1117';
    ctx.fillRect(0, 0, ovGeom.w, ovGeom.h);

    if (CP_DATA.pcb.profile && CP_DATA.pcb.profile.length && edgeVis) {
      ctx.save();
      setBoardOverviewTransform(ctx, ovGeom);
      const edgeActive = state.activeLayer === edgeName;
      ctx.strokeStyle = '#EAB308';
      ctx.fillStyle = state.objects.filledShapes
        ? `rgba(22, 27, 34, ${(0.85 * state.objects.filledShapesAlpha).toFixed(2)})`
        : 'transparent';
      ctx.lineWidth = (edgeActive ? 2.2 : 1.5) / ovGeom.scale;
      ctx.beginPath();
      for (const c of CP_DATA.pcb.profile) {
        const pts = c.pts;
        if (!pts.length) continue;
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
        ctx.closePath();
      }
      if (state.objects.filledShapes) ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    const ovObjKey = computeOvObjKey();
    for (let i = 0; i < drawLayers.length; i++) {
      const lyr = drawLayers[i];
      if (!lyr._ovCanvas || lyr._ovKey !== ovObjKey) continue;
      const isActive = lyr.name === state.activeLayer;
      const isGray = (state.dimMode === 'dim' && !isActive) || state.netColorMode === 'none' || state.netColorMode === 'highlighted';
      const baseAlpha = isGray
        ? (hasNetSel ? 0.16 : 0.30)
        : (isActive ? (hasNetSel ? 0.28 : 0.92) : (hasNetSel ? 0.18 : 0.56));
      ctx.globalAlpha = state.netColorMode === 'highlighted' ? baseAlpha * 0.72 : baseAlpha;
      ctx.filter = isGray ? 'grayscale(1)' : 'none';
      ctx.drawImage(lyr._ovCanvas, 0, 0);
    }
    ctx.filter = 'none';
    ctx.globalAlpha = 1.0;

    if (compVis.top && compOvTop) ctx.drawImage(compOvTop, 0, 0);
    if (compVis.bot && compOvBot) ctx.drawImage(compOvBot, 0, 0);

    ctx.restore();
    pcbOvCompKey = compKey;
    ovCompositeDirty = false;
  }

  function blitOverviewComposite(ctx, w, h) {
    ctx.fillStyle = '#0D1117';
    ctx.fillRect(0, 0, w, h);
    if (!pcbOvComposite.width || !pcbOvComposite.height) return;
    const scale = state.pcbCam.scale;
    const dw = ovGeom.spanX * scale;
    const dh = ovGeom.spanY * scale;
    const dy = state.pcbCam.y - ovGeom.yMax * scale;
    if (!state.flipBoard) {
      const dx = state.pcbCam.x + ovGeom.xMin * scale;
      ctx.drawImage(pcbOvComposite, 0, 0, pcbOvComposite.width, pcbOvComposite.height, dx, dy, dw, dh);
    } else {
      const fxMin = 2 * boardCenterX() - ovGeom.xMax;
      const dx = state.pcbCam.x + fxMin * scale;
      ctx.save();
      ctx.translate(dx + dw, dy);
      ctx.scale(-1, 1);
      ctx.drawImage(pcbOvComposite, 0, 0, pcbOvComposite.width, pcbOvComposite.height, 0, 0, dw, dh);
      ctx.restore();
    }
  }

  function getPolyWorldPath(poly) {
    if (poly._path) return poly._path;
    if (typeof Path2D !== 'undefined') {
      const p2d = new Path2D();
      for (const contour of poly.c) {
        const pts = contour.pts;
        if (!pts || pts.length < 3) continue;
        p2d.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) p2d.lineTo(pts[i][0], pts[i][1]);
        p2d.closePath();
      }
      poly._path = p2d;
      return p2d;
    }
    return null;
  }

  function fillWorldPoly(ctx, poly) {
    const p2d = getPolyWorldPath(poly);
    if (p2d) {
      ctx.fill(p2d, 'evenodd');
      return;
    }
    ctx.beginPath();
    for (const contour of poly.c) {
      const pts = contour.pts;
      if (!pts || pts.length < 3) continue;
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.closePath();
    }
    ctx.fill('evenodd');
  }

  function getCompWorldPath(c) {
    if (c._path) return c._path;
    const pts = c.poly;
    if (!pts || pts.length < 3) return null;
    if (typeof Path2D !== 'undefined') {
      const p2d = new Path2D();
      p2d.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) p2d.lineTo(pts[i][0], pts[i][1]);
      p2d.closePath();
      c._path = p2d;
      return p2d;
    }
    return null;
  }

  function drawWorldPadsBatch(ctx, pads, scale, isDrill, isViaBatch, wxMin, wyMin, wxMax, wyMax, skipSelSet) {
    drawWorldPadsRange(ctx, pads, 0, pads ? pads.length : 0, scale, isDrill, isViaBatch, wxMin, wyMin, wxMax, wyMax, skipSelSet);
  }

  function computePcbStaticKey(drawLayers, hasNetSel, selNetSet, compVis) {
    const parts = [
      state.activeLayer,
      state.dimMode,
      state.flipBoard ? '1' : '0',
      state.netColorMode,
      netVisVersion,
      state.layerVis[getEdgeLayerName()] !== false ? '1' : '0',
      state.objects.tracks ? state.objects.tracksAlpha : '0',
      state.objects.vias ? state.objects.viasAlpha : '0',
      state.objects.pads ? state.objects.padsAlpha : '0',
      state.objects.zones ? state.objects.zonesAlpha : '0',
      state.objects.filledShapes ? state.objects.filledShapesAlpha : '0',
      compVis.top ? '1' : '0',
      compVis.bot ? '1' : '0',
    ];
    for (let i = 0; i < drawLayers.length; i++) parts.push(drawLayers[i].name);
    if (hasNetSel) {
      const sorted = Array.from(selNetSet).sort((a, b) => a - b);
      parts.push('S:' + sorted.join(','));
    }
    return parts.join('|');
  }

  function startHiResJob(w, h, dpr, drawLayers, hasNetSel, selNetSet, compVis, staticKey) {
    const cw = Math.max(1, Math.round(w * PCB_CACHE_OVERSCAN));
    const ch = Math.max(1, Math.round(h * PCB_CACHE_OVERSCAN));
    const padX = (cw - w) * 0.5;
    const padY = (ch - h) * 0.5;
    const cacheDpr = Math.min(dpr, PCB_CACHE_MAX_PX / cw, PCB_CACHE_MAX_PX / ch);
    const physW = Math.max(1, Math.round(cw * cacheDpr));
    const physH = Math.max(1, Math.round(ch * cacheDpr));
    if (pcbHiResStaging.width !== physW) pcbHiResStaging.width = physW;
    if (pcbHiResStaging.height !== physH) pcbHiResStaging.height = physH;

    const sxDpr = physW / cw;
    const syDpr = physH / ch;
    const scale = state.pcbCam.scale;
    const camX = state.pcbCam.x;
    const camY = state.pcbCam.y;
    const flip = state.flipBoard;
    const bcx = boardCenterX();

    const [ax, ay] = screenToPcb(-padX, -padY);
    const [bx, by] = screenToPcb(w + padX, h + padY);
    const wxMin = ax < bx ? ax : bx;
    const wxMax = ax > bx ? ax : bx;
    const wyMin = ay < by ? ay : by;
    const wyMax = ay > by ? ay : by;
    const [cx0, cy0, cx1, cy1] = getCellRange(wxMin, wyMin, wxMax, wyMax);
    const cellsCovered = (cx1 - cx0 + 1) * (cy1 - cy0 + 1);

    const ctx = pcbHiResStagingCtx;
    ctx.save();
    ctx.setTransform(sxDpr, 0, 0, syDpr, 0, 0);
    ctx.fillStyle = '#0D1117';
    ctx.fillRect(0, 0, cw, ch);

    const aMat = (flip ? -scale : scale) * sxDpr;
    const dMat = -scale * syDpr;
    const eMat = (camX + padX + (flip ? 2 * bcx * scale : 0)) * sxDpr;
    const fMat = (camY + padY) * syDpr;
    ctx.setTransform(aMat, 0, 0, dMat, eMat, fMat);

    const edgeName = getEdgeLayerName();
    const edgeVis = state.layerVis[edgeName] !== false;
    if (CP_DATA.pcb.profile && CP_DATA.pcb.profile.length && edgeVis) {
      const edgeActive = state.activeLayer === edgeName;
      ctx.strokeStyle = '#EAB308';
      ctx.fillStyle = state.objects.filledShapes
        ? `rgba(22, 27, 34, ${(0.85 * state.objects.filledShapesAlpha).toFixed(2)})`
        : 'transparent';
      ctx.lineWidth = (edgeActive ? 2.2 : 1.5) / scale;
      ctx.beginPath();
      for (const c of CP_DATA.pcb.profile) {
        const pts = c.pts;
        if (!pts.length) continue;
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
        ctx.closePath();
      }
      if (state.objects.filledShapes) ctx.fill();
      ctx.stroke();
    }
    ctx.restore();

    pcbHiResJob = {
      key: staticKey,
      camX, camY, camScale: scale, dpr, w, h, cw, ch, padX, padY, flip,
      physW, physH, aMat, dMat, eMat, fMat,
      wxMin, wyMin, wxMax, wyMax, cx0, cy0, cx1, cy1,
      useGridCull: cellsCovered <= 1024,
      drawLayers, hasNetSel, selNetSet, compVis,
      layerIdx: 0,
      phase: 0,
      polyList: null,
      simpleList: null,
      voidList: null,
      sIdx: 0,
      vIdx: 0,
      done: false,
    };

    if (!hiResRafId) {
      hiResRafId = requestAnimationFrame(pumpHiResBuild);
    }
  }

  function collectGridPolysForJob(lyr, job) {
    const simple = [];
    const voids = [];
    if (job.useGridCull && lyr._polyGrid) {
      const stampArr = lyr._polyStamp;
      const sid = ++lyr._polyStampId;
      const polys = lyr.polys;
      const pushIdx = (idx) => {
        if (stampArr[idx] === sid) return;
        stampArr[idx] = sid;
        const poly = polys[idx];
        if (!isNetVisibleFast(poly.n)) return;
        if (job.hasNetSel && job.selNetSet.has(poly.n)) return;
        const bb = poly._bbox;
        if (bb[2] < job.wxMin || bb[0] > job.wxMax || bb[3] < job.wyMin || bb[1] > job.wyMax) return;
        if (poly.c.length === 1) simple.push(poly);
        else if (poly.c.length > 1) voids.push(poly);
      };
      for (let cy = job.cy0; cy <= job.cy1; cy++) {
        const rowOff = cy * PCB_GRID_N;
        for (let cx = job.cx0; cx <= job.cx1; cx++) {
          const cell = lyr._polyGrid[rowOff + cx];
          if (!cell) continue;
          for (let k = 0; k < cell.length; k++) pushIdx(cell[k]);
        }
      }
      for (let k = 0; k < lyr._largePolys.length; k++) pushIdx(lyr._largePolys[k]);
    } else {
      const polys = lyr.polys || [];
      for (let k = 0; k < polys.length; k++) {
        const poly = polys[k];
        if (!isNetVisibleFast(poly.n)) continue;
        if (job.hasNetSel && job.selNetSet.has(poly.n)) continue;
        const bb = poly._bbox;
        if (bb && (bb[2] < job.wxMin || bb[0] > job.wxMax || bb[3] < job.wyMin || bb[1] > job.wyMax)) continue;
        if (poly.c.length === 1) simple.push(poly);
        else if (poly.c.length > 1) voids.push(poly);
      }
    }
    return { simple, voids };
  }

  function pumpHiResBuild() {
    hiResRafId = 0;
    const job = pcbHiResJob;
    if (!job || pcbInteracting) return;

    const tStart = performance.now();
    const budgetMs = 8.0;
    const ctx = pcbHiResStagingCtx;
    const scale = job.camScale;
    const subPxPoly = 0.45 / scale;
    const subPxLine = 0.35 / scale;
    const minLineWorld = 0.8 / scale;

    ctx.save();
    ctx.setTransform(job.aMat, 0, 0, job.dMat, job.eMat, job.fMat);

    while (job.layerIdx < job.drawLayers.length) {
      const lyr = job.drawLayers[job.layerIdx];
      const isActive = lyr.name === state.activeLayer;
      const isGray = (state.dimMode === 'dim' && !isActive) || state.netColorMode === 'none';
      const isDrill = lyr.group === 'drill';
      const baseAlpha = isGray
        ? (job.hasNetSel ? 0.14 : 0.28)
        : (isActive ? (job.hasNetSel ? 0.24 : 0.84) : (job.hasNetSel ? 0.16 : 0.48));
      const polyAlpha = isGray
        ? (job.hasNetSel ? 0.08 : 0.16)
        : (isActive ? (job.hasNetSel ? 0.14 : 0.45) : (job.hasNetSel ? 0.08 : 0.22));
      const pAlpha = polyAlpha * state.objects.zonesAlpha;
      const layerCol = (state.netColorMode === 'highlighted')
        ? hexToGray(lyr.color, baseAlpha * 0.7)
        : (isGray ? hexToGray(lyr.color, baseAlpha) : hexToRgba(lyr.color, baseAlpha));
      const layerPolyCol = (state.netColorMode === 'highlighted')
        ? hexToGray(lyr.color, pAlpha * 0.7)
        : (isGray ? hexToGray(lyr.color, pAlpha) : hexToRgba(lyr.color, pAlpha));

      if (job.phase === 0) {
        if (state.objects.zones && lyr.polys && lyr.polys.length) {
          if (!job.simpleList) {
            const collected = collectGridPolysForJob(lyr, job);
            job.simpleList = collected.simple;
            job.voidList = collected.voids;
            job.sIdx = 0;
            job.vIdx = 0;
          }
          ctx.fillStyle = layerPolyCol;
          while (job.sIdx < job.simpleList.length) {
            ctx.beginPath();
            let count = 0;
            while (job.sIdx < job.simpleList.length && count < 512) {
              const poly = job.simpleList[job.sIdx++];
              if (poly._bw < subPxPoly && poly._bh < subPxPoly) continue;
              const pts = poly.c[0].pts;
              if (!pts || pts.length < 3) continue;
              ctx.moveTo(pts[0][0], pts[0][1]);
              for (let k = 1; k < pts.length; k++) ctx.lineTo(pts[k][0], pts[k][1]);
              ctx.closePath();
              count++;
            }
            if (count > 0) ctx.fill();
            if (performance.now() - tStart >= budgetMs) {
              ctx.restore();
              hiResRafId = requestAnimationFrame(pumpHiResBuild);
              return;
            }
          }
          let vStep = 0;
          while (job.vIdx < job.voidList.length) {
            const poly = job.voidList[job.vIdx++];
            if (poly._bw < subPxPoly && poly._bh < subPxPoly) continue;
            fillWorldPoly(ctx, poly);
            vStep++;
            if ((vStep & 7) === 0 && performance.now() - tStart >= budgetMs) {
              ctx.restore();
              hiResRafId = requestAnimationFrame(pumpHiResBuild);
              return;
            }
          }
        }
        job.simpleList = null;
        job.voidList = null;
        job.phase = 1;
      }

      if (job.phase === 1) {
        if (state.objects.tracks) {
          ctx.globalAlpha = state.objects.tracksAlpha;
          ctx.strokeStyle = layerCol;
          ctx.lineCap = 'round';
          if (lyr.lines && lyr.lines.length) {
            if (job.useGridCull && lyr._lineGrid) {
              const stampArr = lyr._lineStamp;
              const sid = ++lyr._lineStampId;
              const lines = lyr.lines;
              const subBuckets = new Map();
              const collectLineIdx = (idx) => {
                if (stampArr[idx] === sid) return;
                stampArr[idx] = sid;
                const seg = lines[idx];
                const nidx = seg[5];
                if (!isNetVisibleFast(nidx)) return;
                if (job.hasNetSel && job.selNetSet.has(nidx)) return;
                const hw = seg[4] * 0.5;
                const x0 = seg[0] < seg[2] ? seg[0] : seg[2];
                const x1 = seg[0] > seg[2] ? seg[0] : seg[2];
                const y0 = seg[1] < seg[3] ? seg[1] : seg[3];
                const y1 = seg[1] > seg[3] ? seg[1] : seg[3];
                if (x1 + hw < job.wxMin || x0 - hw > job.wxMax || y1 + hw < job.wyMin || y0 - hw > job.wyMax) return;
                if ((x1 - x0) < subPxLine && (y1 - y0) < subPxLine && seg[4] < subPxLine) return;
                const bKey = Math.round(seg[4] * 200);
                let arr = subBuckets.get(bKey);
                if (!arr) { arr = []; subBuckets.set(bKey, arr); }
                arr.push(seg);
              };
              for (let cy = job.cy0; cy <= job.cy1; cy++) {
                const rowOff = cy * PCB_GRID_N;
                for (let cx = job.cx0; cx <= job.cx1; cx++) {
                  const cell = lyr._lineGrid[rowOff + cx];
                  if (!cell) continue;
                  for (let k = 0; k < cell.length; k++) collectLineIdx(cell[k]);
                }
              }
              for (let k = 0; k < lyr._largeLines.length; k++) collectLineIdx(lyr._largeLines[k]);
              for (const segs of subBuckets.values()) {
                const seg0 = segs[0];
                ctx.lineWidth = seg0[4] > minLineWorld ? seg0[4] : minLineWorld;
                ctx.beginPath();
                for (let k = 0; k < segs.length; k++) {
                  const s = segs[k];
                  ctx.moveTo(s[0], s[1]);
                  ctx.lineTo(s[2], s[3]);
                }
                ctx.stroke();
              }
            } else if (lyr._lineBuckets) {
              for (let bi = 0; bi < lyr._lineBuckets.length; bi++) {
                const bucket = lyr._lineBuckets[bi];
                const bw = bucket.w;
                const hw = bw * 0.5;
                const segs = bucket.segs;
                ctx.lineWidth = bw > minLineWorld ? bw : minLineWorld;
                ctx.beginPath();
                let count = 0;
                for (let k = 0; k < segs.length; k++) {
                  const seg = segs[k];
                  const nidx = seg[5];
                  if (!isNetVisibleFast(nidx)) continue;
                  if (job.hasNetSel && job.selNetSet.has(nidx)) continue;
                  const x0 = seg[0] < seg[2] ? seg[0] : seg[2];
                  const x1 = seg[0] > seg[2] ? seg[0] : seg[2];
                  const y0 = seg[1] < seg[3] ? seg[1] : seg[3];
                  const y1 = seg[1] > seg[3] ? seg[1] : seg[3];
                  if (x1 + hw < job.wxMin || x0 - hw > job.wxMax || y1 + hw < job.wyMin || y0 - hw > job.wyMax) continue;
                  if ((x1 - x0) < subPxLine && (y1 - y0) < subPxLine && bw < subPxLine) continue;
                  ctx.moveTo(seg[0], seg[1]);
                  ctx.lineTo(seg[2], seg[3]);
                  count++;
                }
                if (count > 0) ctx.stroke();
              }
            }
          }
          if (lyr.arcs && lyr.arcs.length) {
            const arcs = lyr.arcs;
            const metas = lyr._arcMeta;
            for (let ai = 0; ai < arcs.length; ai++) {
              const arc = arcs[ai];
              const nidx = arc[8];
              if (!isNetVisibleFast(nidx)) continue;
              if (job.hasNetSel && job.selNetSet.has(nidx)) continue;
              const m = metas[ai];
              if (m.r * scale < 0.2) continue;
              if (m.x1 < job.wxMin || m.x0 > job.wxMax || m.y1 < job.wyMin || m.y0 > job.wyMax) continue;
              ctx.lineWidth = arc[7] > minLineWorld ? arc[7] : minLineWorld;
              ctx.beginPath();
              ctx.arc(arc[4], arc[5], m.r, m.sa, m.ea, m.acw);
              ctx.stroke();
            }
          }
          ctx.globalAlpha = 1.0;
        }
        job.phase = 2;
      }

      if (job.phase === 2) {
        ctx.fillStyle = layerCol;
        if (job.useGridCull && lyr._padGrid && lyr.pads.length > 0) {
          const stampArr = lyr._padStamp;
          const sid = ++lyr._padStampId;
          const pads = lyr.pads;
          const visPads = state.objects.pads && !isDrill ? [] : null;
          const visVias = state.objects.vias ? [] : null;
          const collectPadIdx = (idx) => {
            if (stampArr[idx] === sid) return;
            stampArr[idx] = sid;
            const p = pads[idx];
            const isVia = isDrill || (p[7] === 1);
            if (isVia) { if (visVias) visVias.push(p); }
            else { if (visPads) visPads.push(p); }
          };
          for (let cy = job.cy0; cy <= job.cy1; cy++) {
            const rowOff = cy * PCB_GRID_N;
            for (let cx = job.cx0; cx <= job.cx1; cx++) {
              const cell = lyr._padGrid[rowOff + cx];
              if (!cell) continue;
              for (let k = 0; k < cell.length; k++) collectPadIdx(cell[k]);
            }
          }
          for (let k = 0; k < lyr._largePads.length; k++) collectPadIdx(lyr._largePads[k]);
          if (visPads && visPads.length) {
            ctx.globalAlpha = state.objects.padsAlpha;
            drawWorldPadsBatch(ctx, visPads, scale, isDrill, false, job.wxMin, job.wyMin, job.wxMax, job.wyMax, job.hasNetSel ? job.selNetSet : null);
          }
          if (visVias && visVias.length) {
            ctx.globalAlpha = state.objects.viasAlpha;
            drawWorldPadsBatch(ctx, visVias, scale, isDrill, true, job.wxMin, job.wyMin, job.wxMax, job.wyMax, job.hasNetSel ? job.selNetSet : null);
          }
          ctx.globalAlpha = 1.0;
        } else {
          if (!isDrill && state.objects.pads && lyr._nonViaPads && lyr._nonViaPads.length) {
            ctx.globalAlpha = state.objects.padsAlpha;
            drawWorldPadsBatch(ctx, lyr._nonViaPads, scale, false, false, job.wxMin, job.wyMin, job.wxMax, job.wyMax, job.hasNetSel ? job.selNetSet : null);
          }
          if (state.objects.vias && lyr._vias && lyr._vias.length) {
            ctx.globalAlpha = state.objects.viasAlpha;
            drawWorldPadsBatch(ctx, lyr._vias, scale, isDrill, true, job.wxMin, job.wyMin, job.wxMax, job.wyMax, job.hasNetSel ? job.selNetSet : null);
          }
          ctx.globalAlpha = 1.0;
        }
        job.layerIdx++;
        job.phase = 0;
        if (job.layerIdx < job.drawLayers.length && performance.now() - tStart >= budgetMs) {
          ctx.restore();
          hiResRafId = requestAnimationFrame(pumpHiResBuild);
          return;
        }
      }
    }

    // Batched unselected component boundary outlines
    if (job.compVis.top || job.compVis.bot) {
      const comps = CP_DATA.pcb.components || [];
      const topPath = typeof Path2D !== 'undefined' ? new Path2D() : null;
      const botPath = typeof Path2D !== 'undefined' ? new Path2D() : null;
      let hasTop = false, hasBot = false;
      const appendCompPoly = (c, isTop) => {
        if (c.side === 'top' && !job.compVis.top) return;
        if (c.side === 'bot' && !job.compVis.bot) return;
        const pts = c.poly;
        if (!pts || pts.length < 3) return;
        const bb = c.bbox;
        if (bb && (bb[2] < job.wxMin || bb[0] > job.wxMax || bb[3] < job.wyMin || bb[1] > job.wyMax)) return;
        const target = isTop ? topPath : botPath;
        if (target) {
          const p2d = getCompWorldPath(c);
          if (p2d) {
            target.addPath(p2d);
            if (isTop) hasTop = true; else hasBot = true;
          }
        }
      };
      if (job.useGridCull && compGrid) {
        const sid = ++compStampId;
        const visitCompIdx = (idx) => {
          if (compStamp[idx] === sid) return;
          compStamp[idx] = sid;
          const c = comps[idx];
          appendCompPoly(c, c.side === 'top');
        };
        for (let cy = job.cy0; cy <= job.cy1; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = job.cx0; cx <= job.cx1; cx++) {
            const cell = compGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length; k++) visitCompIdx(cell[k]);
          }
        }
        for (let k = 0; k < largeComps.length; k++) visitCompIdx(largeComps[k]);
      } else {
        for (let k = 0; k < comps.length; k++) {
          const c = comps[k];
          appendCompPoly(c, c.side === 'top');
        }
      }
      ctx.lineWidth = 1.05 / scale;
      if (hasTop && topPath) {
        ctx.strokeStyle = 'rgba(251, 191, 36, 0.72)';
        ctx.stroke(topPath);
      }
      if (hasBot && botPath) {
        ctx.strokeStyle = 'rgba(96, 165, 250, 0.72)';
        ctx.stroke(botPath);
      }
    }

    ctx.restore();

    // Swap completed staging bitmap into pcbHiResCanvas
    if (pcbHiResCanvas.width !== job.physW) pcbHiResCanvas.width = job.physW;
    if (pcbHiResCanvas.height !== job.physH) pcbHiResCanvas.height = job.physH;
    const hctx = pcbHiResCanvas.getContext('2d', { alpha: false });
    hctx.setTransform(1, 0, 0, 1, 0, 0);
    hctx.drawImage(pcbHiResStaging, 0, 0);

    pcbCacheState.valid = true;
    pcbCacheState.key = job.key;
    pcbCacheState.camX = job.camX;
    pcbCacheState.camY = job.camY;
    pcbCacheState.camScale = job.camScale;
    pcbCacheState.dpr = job.dpr;
    pcbCacheState.w = job.w;
    pcbCacheState.h = job.h;
    pcbCacheState.cw = job.cw;
    pcbCacheState.ch = job.ch;
    pcbCacheState.padX = job.padX;
    pcbCacheState.padY = job.padY;
    pcbCacheState.flip = job.flip;
    pcbHiResJob = null;
    scheduleRenderPcb();
  }

  let pcbStallTimer = 0;
  let pcbSafeMode = false;
  function clearPcbStallWatchdog() {
    if (pcbStallTimer) {
      clearTimeout(pcbStallTimer);
      pcbStallTimer = 0;
    }
  }
  function armPcbStallWatchdog(reason) {
    clearPcbStallWatchdog();
    pcbStallTimer = setTimeout(() => {
      pcbStallTimer = 0;
      if (!CP_DATA) return;
      console.warn('[xprobe] PCB render stalled >5s (' + reason + '); recovering...');
      abortHiResJob();
      if (ovPumpRaf) { cancelAnimationFrame(ovPumpRaf); ovPumpRaf = 0; }
      pcbCacheState.valid = false;
      pcbSafeMode = true;
      try {
        renderPcb();
      } catch (e) {
        console.error('[xprobe] PCB recovery render failed:', e);
      }
      pcbSafeMode = false;
    }, 5000);
  }

  function renderPcb() {
    const dpr = window.devicePixelRatio || 1;
    const w = pcbCanvas.width / dpr;
    const h = pcbCanvas.height / dpr;
    if (w <= 0 || h <= 0) return;
    armPcbStallWatchdog('renderPcb');
    pcbCtx.save();
    try {
    pcbCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

    if (!CP_DATA) {
      pcbCtx.fillStyle = '#0D1117';
      pcbCtx.fillRect(0, 0, w, h);
      drawCanvasWatermark(pcbCtx, w, h, true);
      pcbCtx.restore();
      return;
    }

    const scale = state.pcbCam.scale;
    const nets = CP_DATA.pcb.nets || [];
    const selCompSet = getSelectedCompSet();
    const selNetSet = getSelectedNetIdxSet();
    const hasNetSel = selNetSet.size > 0;
    const compVis = getCompVisibility();
    const drawLayers = getOrderedVisibleLayers();

    // Kick off non-blocking progressive overview build if any visible layer needs rasterizing
    ensureOverviewPump();

    // Static layer blit: prefer crisp zoomed-in hi-res cache if valid & covering viewport, else <0.5ms overview composite
    const staticKey = computePcbStaticKey(drawLayers, hasNetSel, selNetSet, compVis);
    const sameDim = pcbCacheState.valid &&
      pcbCacheState.key === staticKey &&
      pcbCacheState.w === w &&
      pcbCacheState.h === h &&
      pcbCacheState.dpr === dpr;

    let blittedHiRes = false;
    if (sameDim && pcbHiResCanvas.width > 0) {
      const camMatch =
        pcbCacheState.camX === state.pcbCam.x &&
        pcbCacheState.camY === state.pcbCam.y &&
        pcbCacheState.camScale === scale;
      if (camMatch) {
        pcbCtx.drawImage(
          pcbHiResCanvas,
          0, 0, pcbHiResCanvas.width, pcbHiResCanvas.height,
          -pcbCacheState.padX, -pcbCacheState.padY, pcbCacheState.cw, pcbCacheState.ch
        );
        blittedHiRes = true;
      } else if (pcbInteracting) {
        const r = scale / pcbCacheState.camScale;
        const dstX = state.pcbCam.x + (-pcbCacheState.padX - pcbCacheState.camX) * r;
        const dstY = state.pcbCam.y + (-pcbCacheState.padY - pcbCacheState.camY) * r;
        const dstW = pcbCacheState.cw * r;
        const dstH = pcbCacheState.ch * r;
        if (r <= 2.0 && r >= 0.5 && dstX <= 2 && dstY <= 2 && (dstX + dstW) >= (w - 2) && (dstY + dstH) >= (h - 2)) {
          pcbCtx.fillStyle = '#0D1117';
          pcbCtx.fillRect(0, 0, w, h);
          pcbCtx.drawImage(
            pcbHiResCanvas,
            0, 0, pcbHiResCanvas.width, pcbHiResCanvas.height,
            dstX, dstY, dstW, dstH
          );
          blittedHiRes = true;
        }
      }
    }

    if (!blittedHiRes) {
      ensurePcbOvComposite(drawLayers, hasNetSel, compVis);
      blitOverviewComposite(pcbCtx, w, h);
      if (!pcbInteracting && scale > ovGeom.scale * 1.25) {
        const matchesJob = pcbHiResJob &&
          pcbHiResJob.key === staticKey &&
          pcbHiResJob.camX === state.pcbCam.x &&
          pcbHiResJob.camY === state.pcbCam.y &&
          pcbHiResJob.camScale === scale &&
          pcbHiResJob.w === w &&
          pcbHiResJob.h === h &&
          pcbHiResJob.dpr === dpr;
        if (!matchesJob) {
          abortHiResJob();
          startHiResJob(w, h, dpr, drawLayers, hasNetSel, selNetSet, compVis, staticKey);
        }
      }
    }

    // World bounds of live viewport
    const [ax, ay] = screenToPcb(0, 0);
    const [bx, by] = screenToPcb(w, h);
    const wxMin = ax < bx ? ax : bx;
    const wxMax = ax > bx ? ax : bx;
    const wyMin = ay < by ? ay : by;
    const wyMax = ay > by ? ay : by;

    // 1. Dynamic mm grid (lightweight overlay)
    state.pcbGridMm = scale >= 60 ? 0.5 : (scale >= 22 ? 1.0 : 2.0);
    if (scale >= 8) {
      const stepMm = state.pcbGridMm;
      pcbCtx.strokeStyle = 'rgba(255, 255, 255, 0.045)';
      pcbCtx.lineWidth = 1;
      pcbCtx.beginPath();
      for (let gx = Math.floor(wxMin / stepMm) * stepMm; gx <= wxMax; gx += stepMm) {
        const [sx] = pcbToScreen(gx, 0);
        pcbCtx.moveTo(sx, 0);
        pcbCtx.lineTo(sx, h);
      }
      for (let gy = Math.floor(wyMin / stepMm) * stepMm; gy <= wyMax; gy += stepMm) {
        const [, sy] = pcbToScreen(0, gy);
        pcbCtx.moveTo(0, sy);
        pcbCtx.lineTo(w, sy);
      }
      pcbCtx.stroke();
    }

    // 4d. Highlighted Net pass (O(1) per selected net via _byNet* maps, width-batched & time-budgeted)
    if (hasNetSel && !pcbSafeMode) {
      const hiStart = performance.now();
      const HI_BUDGET_MS = 140;
      const bcx = boardCenterX();
      const flip = state.flipBoard;
      const aMat = (flip ? -scale : scale) * dpr;
      const dMat = -scale * dpr;
      const eMat = (state.pcbCam.x + (flip ? 2 * bcx * scale : 0)) * dpr;
      const fMat = state.pcbCam.y * dpr;

      pcbCtx.save();
      pcbCtx.setTransform(aMat, 0, 0, dMat, eMat, fMat);
      const minHiLine = 2.2 / scale;

      for (const lyr of drawLayers) {
        if (performance.now() - hiStart > HI_BUDGET_MS) break;
        const isActive = lyr.name === state.activeLayer;
        const isDrill = lyr.group === 'drill';
        const hiColor = (state.dimMode === 'dim' && !isActive)
          ? 'rgba(235, 235, 235, 0.88)'
          : brightenHex(lyr.color, 1.35);
        const hiPolyColor = (state.dimMode === 'dim' && !isActive)
          ? `rgba(215, 215, 215, ${(0.45 * state.objects.zonesAlpha).toFixed(2)})`
          : hexToRgba(lyr.color, 0.65 * state.objects.zonesAlpha);
        const hiStroke = (state.dimMode === 'dim' && !isActive) ? 'rgba(255, 255, 255, 0.95)' : '#FFFFFF';

        if (state.objects.zones && lyr._byNetPolys) {
          pcbCtx.fillStyle = hiPolyColor;
          for (const nidx of selNetSet) {
            if (!isNetVisibleFast(nidx)) continue;
            const polys = lyr._byNetPolys.get(nidx);
            if (!polys) continue;
            for (let pi = 0; pi < polys.length; pi++) {
              if ((pi & 15) === 0 && performance.now() - hiStart > HI_BUDGET_MS) break;
              const poly = polys[pi];
              const bb = poly._bbox;
              if (bb && (bb[2] < wxMin || bb[0] > wxMax || bb[3] < wyMin || bb[1] > wyMax)) continue;
              fillWorldPoly(pcbCtx, poly);
            }
          }
        }

        // Count visible highlight primitives so heavy nets (e.g. GND) skip expensive shadowBlur
        let estItems = 0;
        for (const nidx of selNetSet) {
          if (!isNetVisibleFast(nidx)) continue;
          estItems += (lyr._byNetLines?.get(nidx)?.length || 0) + (lyr._byNetPads?.get(nidx)?.length || 0);
        }
        const useGlow = estItems <= 250;

        pcbCtx.save();
        pcbCtx.strokeStyle = hiColor;
        pcbCtx.lineCap = 'round';
        if (useGlow) {
          pcbCtx.shadowColor = (state.dimMode === 'dim' && !isActive) ? 'rgba(255,255,255,0.6)' : lyr.color;
          pcbCtx.shadowBlur = isActive ? 10 : 4;
        } else {
          pcbCtx.shadowBlur = 0;
        }

        if (state.objects.tracks) {
          const widthBuckets = new Map();
          for (const nidx of selNetSet) {
            if (!isNetVisibleFast(nidx)) continue;
            const segs = lyr._byNetLines ? lyr._byNetLines.get(nidx) : null;
            if (segs && segs.length) {
              for (let si = 0; si < segs.length; si++) {
                if ((si & 255) === 0 && performance.now() - hiStart > HI_BUDGET_MS) break;
                const seg = segs[si];
                const hw = seg[4] * 0.5;
                if (Math.max(seg[0], seg[2]) + hw < wxMin || Math.min(seg[0], seg[2]) - hw > wxMax ||
                    Math.max(seg[1], seg[3]) + hw < wyMin || Math.min(seg[1], seg[3]) - hw > wyMax) continue;
                const lw = seg[4] > minHiLine ? seg[4] : minHiLine;
                const qKey = Math.round(lw * 20);
                let arr = widthBuckets.get(qKey);
                if (!arr) { arr = { w: lw, segs: [] }; widthBuckets.set(qKey, arr); }
                arr.segs.push(seg);
              }
            }
            const arcIdxs = lyr._byNetArcs ? lyr._byNetArcs.get(nidx) : null;
            if (arcIdxs && arcIdxs.length) {
              for (let ai2 = 0; ai2 < arcIdxs.length; ai2++) {
                if ((ai2 & 127) === 0 && performance.now() - hiStart > HI_BUDGET_MS) break;
                const ai = arcIdxs[ai2];
                const arc = lyr.arcs[ai];
                const m = lyr._arcMeta[ai];
                if (m.r * scale < 0.2) continue;
                if (m.x1 < wxMin || m.x0 > wxMax || m.y1 < wyMin || m.y0 > wyMax) continue;
                pcbCtx.lineWidth = arc[7] > minHiLine ? arc[7] : minHiLine;
                pcbCtx.beginPath();
                pcbCtx.arc(arc[4], arc[5], m.r, m.sa, m.ea, m.acw);
                pcbCtx.stroke();
              }
            }
          }
          for (const b of widthBuckets.values()) {
            if (performance.now() - hiStart > HI_BUDGET_MS) break;
            pcbCtx.lineWidth = b.w;
            for (let k = 0; k < b.segs.length; k += 512) {
              const end = Math.min(b.segs.length, k + 512);
              pcbCtx.beginPath();
              for (let j = k; j < end; j++) {
                const seg = b.segs[j];
                pcbCtx.moveTo(seg[0], seg[1]);
                pcbCtx.lineTo(seg[2], seg[3]);
              }
              pcbCtx.stroke();
            }
          }
        }

        pcbCtx.fillStyle = hiColor;
        const padRings = [];
        for (const nidx of selNetSet) {
          if (performance.now() - hiStart > HI_BUDGET_MS) break;
          if (!isNetVisibleFast(nidx)) continue;
          const pads = lyr._byNetPads ? lyr._byNetPads.get(nidx) : null;
          if (!pads || !pads.length) continue;
          const visBatch = [];
          for (const p of pads) {
            const isVia = isDrill || (p[7] === 1);
            if (isVia && !state.objects.vias) continue;
            if (!isVia && !state.objects.pads) continue;
            visBatch.push(p);
            if (isActive && padRings.length < 1500) padRings.push(p);
          }
          if (visBatch.length) {
            drawWorldPadsBatch(pcbCtx, visBatch, scale, isDrill, isDrill, wxMin, wyMin, wxMax, wyMax, null);
          }
        }
        if (isActive && padRings.length) {
          pcbCtx.shadowBlur = 0;
          pcbCtx.strokeStyle = hiStroke;
          pcbCtx.lineWidth = 1.2 / scale;
          pcbCtx.beginPath();
          for (const p of padRings) {
            const r = Math.max(p[3], p[4]) * 0.55 + 1.5 / scale;
            pcbCtx.moveTo(p[0] + r, p[1]);
            pcbCtx.arc(p[0], p[1], r, 0, Math.PI * 2);
          }
          pcbCtx.stroke();
        }
        pcbCtx.restore();
      }
      pcbCtx.restore();
    }

    const [cx0, cy0, cx1, cy1] = getCellRange(wxMin, wyMin, wxMax, wyMax);
    const cellsCovered = (cx1 - cx0 + 1) * (cy1 - cy0 + 1);
    const useGridCull = cellsCovered <= 1024;

    // 5. Net name text overlays on traces & pads ONLY (skipped during fast pan/zoom, rendered crisply on settle)
    const showNetText = !pcbInteracting && state.objects.netNames && state.netLabelMode !== 'none';
    if (showNetText && (scale >= 12 || hasNetSel)) {
      pcbCtx.save();
      pcbCtx.textAlign = 'center';
      pcbCtx.textBaseline = 'middle';
      const activeObj = layerByName[state.activeLayer];
      const labelLayers = state.dimMode === 'normal'
        ? drawLayers.filter(l => l.group === 'copper')
        : (activeObj && state.layerVis[activeObj.name] !== false ? [activeObj] : []);

      const seenNetCells = new Set();
      let drawnNetLabels = 0;
      const MAX_NET_LABELS = 240;

      for (const lyr of labelLayers) {
        if (drawnNetLabels >= MAX_NET_LABELS) break;
        const isActive = lyr.name === state.activeLayer;

        if (state.objects.tracks && lyr.lines && lyr.lines.length) {
          const traceCandidates = [];
          const considerSeg = (seg) => {
            const nidx = seg[5];
            if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$' || !isNetVisibleFast(nidx)) return;
            const isSelNet = selNetSet.has(nidx);
            if (state.netLabelMode === 'selected' && !isSelNet) return;
            if (!isSelNet && scale < 26) return;
            if (hasNetSel && !isSelNet && !isActive) return;
            const [x1, y1] = pcbToScreen(seg[0], seg[1]);
            const [x2, y2] = pcbToScreen(seg[2], seg[3]);
            if ((x1 < -50 && x2 < -50) || (x1 > w + 50 && x2 > w + 50) || (y1 < -50 && y2 < -50) || (y1 > h + 50 && y2 > h + 50)) return;
            const lenPx = Math.hypot(x2 - x1, y2 - y1);
            if (lenPx < 24) return;
            traceCandidates.push({ seg, nidx, isSelNet, x1, y1, x2, y2, lenPx });
          };

          if (state.netLabelMode === 'selected' || (hasNetSel && !isActive)) {
            for (const nidx of selNetSet) {
              const segs = lyr._byNetLines ? lyr._byNetLines.get(nidx) : null;
              if (segs) for (let k = 0; k < segs.length; k++) considerSeg(segs[k]);
            }
          } else if (useGridCull && lyr._lineGrid) {
            const stampArr = lyr._lineStamp;
            const sid = ++lyr._lineStampId;
            for (let cy = cy0; cy <= cy1; cy++) {
              const rowOff = cy * PCB_GRID_N;
              for (let cx = cx0; cx <= cx1; cx++) {
                const cell = lyr._lineGrid[rowOff + cx];
                if (!cell) continue;
                for (let k = 0; k < cell.length; k++) {
                  const idx = cell[k];
                  if (stampArr[idx] === sid) continue;
                  stampArr[idx] = sid;
                  considerSeg(lyr.lines[idx]);
                }
              }
            }
            for (let k = 0; k < lyr._largeLines.length; k++) {
              const idx = lyr._largeLines[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              considerSeg(lyr.lines[idx]);
            }
          } else {
            for (let k = 0; k < lyr.lines.length; k++) considerSeg(lyr.lines[k]);
          }

          traceCandidates.sort((a, b) => (b.isSelNet - a.isSelNet) || (b.lenPx - a.lenPx));

          for (const tc of traceCandidates) {
            if (drawnNetLabels >= MAX_NET_LABELS) break;
            const { seg, nidx, isSelNet, x1, y1, x2, y2, lenPx } = tc;
            const mx = (x1 + x2) * 0.5;
            const my = (y1 + y2) * 0.5;
            const cellKey = `L:${lyr.name}:${nidx}:${Math.round(mx / 65)}:${Math.round(my / 65)}`;
            if (seenNetCells.has(cellKey)) continue;
            seenNetCells.add(cellKey);

            const widPx = seg[4] * scale;
            const fontSize = Math.min(Math.max(widPx * 0.85, 8.0), 11.5);
            if (lenPx < fontSize * 2.2) continue;

            const name = nets[nidx];
            let ang = Math.atan2(y2 - y1, x2 - x1);
            if (ang > Math.PI * 0.5 || ang < -Math.PI * 0.5) ang += Math.PI;

            pcbCtx.save();
            pcbCtx.translate(mx, my);
            pcbCtx.rotate(ang);
            pcbCtx.font = `600 ${fontSize.toFixed(1)}px "Roboto Mono", monospace`;
            const maxChars = Math.max(3, Math.floor(lenPx / (fontSize * 0.6)));
            const txt = name.length > maxChars ? name.slice(0, maxChars - 1) + '…' : name;
            const tw = pcbCtx.measureText(txt).width;
            pcbCtx.fillStyle = isSelNet ? 'rgba(15, 23, 42, 0.88)' : 'rgba(13, 17, 23, 0.72)';
            pcbCtx.fillRect(-tw * 0.5 - 2.5, -fontSize * 0.56, tw + 5, fontSize * 1.12);
            pcbCtx.fillStyle = isSelNet ? '#FEF08A' : 'rgba(241, 245, 249, 0.94)';
            pcbCtx.fillText(txt, 0, 0.5);
            pcbCtx.restore();
            drawnNetLabels++;
          }
        }

        if ((state.objects.pads || state.objects.vias) && lyr.pads && lyr.pads.length) {
          const considerPad = (p) => {
            if (drawnNetLabels >= MAX_NET_LABELS) return;
            const isVia = (p[7] === 1);
            if (isVia && !state.objects.vias) return;
            if (!isVia && !state.objects.pads) return;
            const nidx = p[6];
            if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$' || !isNetVisibleFast(nidx)) return;
            const isSelNet = selNetSet.has(nidx);
            if (state.netLabelMode === 'selected' && !isSelNet) return;
            const pwPx = Math.max(p[3], p[4]) * scale;
            if (pwPx < (isSelNet ? 8 : 11)) return;
            const [sx, sy] = pcbToScreen(p[0], p[1]);
            if (sx < -40 || sx > w + 40 || sy < -40 || sy > h + 40) return;
            const cellKey = `P:${lyr.name}:${nidx}:${Math.round(sx / 28)}:${Math.round(sy / 28)}`;
            if (!isSelNet && seenNetCells.has(cellKey)) return;
            seenNetCells.add(cellKey);

            const name = nets[nidx];
            const fontSize = Math.min(Math.max(pwPx * 0.3, 7.5), 11);
            pcbCtx.font = `600 ${fontSize.toFixed(1)}px "Roboto Mono", monospace`;
            const maxChars = Math.max(2, Math.floor(Math.max(pwPx, 22) / (fontSize * 0.6)));
            const txt = name.length > maxChars ? name.slice(0, maxChars - 1) + '…' : name;
            const tw = pcbCtx.measureText(txt).width;
            pcbCtx.fillStyle = isSelNet ? 'rgba(15, 23, 42, 0.88)' : 'rgba(0, 0, 0, 0.75)';
            pcbCtx.fillRect(sx - tw * 0.5 - 2, sy - fontSize * 0.55, tw + 4, fontSize * 1.1);
            pcbCtx.fillStyle = isSelNet ? '#FEF08A' : '#F8FAFC';
            pcbCtx.fillText(txt, sx, sy + 0.5);
            drawnNetLabels++;
          };

          if (state.netLabelMode === 'selected') {
            for (const nidx of selNetSet) {
              const pads = lyr._byNetPads ? lyr._byNetPads.get(nidx) : null;
              if (pads) for (let k = 0; k < pads.length; k++) considerPad(pads[k]);
            }
          } else if (useGridCull && lyr._padGrid) {
            const stampArr = lyr._padStamp;
            const sid = ++lyr._padStampId;
            for (let cy = cy0; cy <= cy1 && drawnNetLabels < MAX_NET_LABELS; cy++) {
              const rowOff = cy * PCB_GRID_N;
              for (let cx = cx0; cx <= cx1 && drawnNetLabels < MAX_NET_LABELS; cx++) {
                const cell = lyr._padGrid[rowOff + cx];
                if (!cell) continue;
                for (let k = 0; k < cell.length && drawnNetLabels < MAX_NET_LABELS; k++) {
                  const idx = cell[k];
                  if (stampArr[idx] === sid) continue;
                  stampArr[idx] = sid;
                  considerPad(lyr.pads[idx]);
                }
              }
            }
            for (let k = 0; k < lyr._largePads.length && drawnNetLabels < MAX_NET_LABELS; k++) {
              const idx = lyr._largePads[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              considerPad(lyr.pads[idx]);
            }
          } else {
            for (let k = 0; k < lyr.pads.length && drawnNetLabels < MAX_NET_LABELS; k++) {
              considerPad(lyr.pads[k]);
            }
          }
        }
      }
      pcbCtx.restore();
    }

    // 6. Selected / Hovered component outlines + pins + Component Designator labels
    const comps = CP_DATA.pcb.components || [];
    const selPinsByRef = new Map();
    for (let i = 0; i < state.selection.length; i++) {
      const s = state.selection[i];
      if (s.type === 'pin' && s.ref) {
        let arr = selPinsByRef.get(s.ref);
        if (!arr) { arr = []; selPinsByRef.set(s.ref, arr); }
        arr.push(s);
      }
    }

    const drawCompLabel = (c, isSel, isHov) => {
      const [cx, cy] = pcbToScreen(c.x, c.y);
      if (cx < -60 || cx > w + 60 || cy < -60 || cy > h + 60) return false;
      const bwPx = (c.bbox[2] - c.bbox[0]) * scale;
      const bhPx = (c.bbox[3] - c.bbox[1]) * scale;
      const maxDim = Math.max(bwPx, bhPx);
      if (!isSel && !isHov && maxDim < 11) return false;

      const bomVal = ownGet(CP_DATA.bom, c.refdes)?.value || '';
      const lblText = (state.objects.references || isSel || isHov)
        ? (state.objects.values && bomVal ? `${c.refdes} (${bomVal})` : c.refdes)
        : bomVal;
      if (!lblText) return false;

      const fontSize = isSel
        ? Math.max(11, Math.min(15, maxDim * 0.35))
        : Math.max(8, Math.min(12.5, maxDim * 0.32));
      pcbCtx.save();
      pcbCtx.font = `600 ${fontSize.toFixed(1)}px "Roboto Mono", monospace`;
      pcbCtx.textAlign = 'center';
      pcbCtx.textBaseline = 'middle';

      if (isSel) {
        const tw = pcbCtx.measureText(lblText).width;
        pcbCtx.fillStyle = '#FACC15';
        pcbCtx.fillRect(cx - tw * 0.5 - 4, cy - fontSize * 0.62, tw + 8, fontSize * 1.24);
        pcbCtx.fillStyle = '#0D1117';
        pcbCtx.fillText(lblText, cx, cy + 0.5);
      } else {
        pcbCtx.fillStyle = 'rgba(0, 0, 0, 0.78)';
        pcbCtx.fillText(lblText, cx + 0.7, cy + 0.7);
        pcbCtx.fillStyle = c.side === 'top' ? '#FDE68A' : '#93C5FD';
        pcbCtx.fillText(lblText, cx, cy);
      }
      pcbCtx.restore();
      return true;
    };

    // 6a. Non-selected component labels (only when settled and visible)
    if (!pcbInteracting && (state.objects.references || state.objects.values) && (compVis.top || compVis.bot)) {
      let drawnLabels = 0;
      const MAX_COMP_LABELS = 350;
      const hovCompId = (state.hoverPcb && state.hoverPcb.type === 'comp') ? state.hoverPcb.id : null;
      const visitLabelComp = (c) => {
        if (drawnLabels >= MAX_COMP_LABELS) return;
        if (c.side === 'top' && !compVis.top) return;
        if (c.side === 'bot' && !compVis.bot) return;
        if (selCompSet.has(c.refdes) || hovCompId === c.refdes) return;
        if (drawCompLabel(c, false, false)) drawnLabels++;
      };
      if (useGridCull && compGrid) {
        const sid = ++compStampId;
        for (let cy = cy0; cy <= cy1 && drawnLabels < MAX_COMP_LABELS; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = cx0; cx <= cx1 && drawnLabels < MAX_COMP_LABELS; cx++) {
            const cell = compGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length && drawnLabels < MAX_COMP_LABELS; k++) {
              const idx = cell[k];
              if (compStamp[idx] === sid) continue;
              compStamp[idx] = sid;
              visitLabelComp(comps[idx]);
            }
          }
        }
        for (let k = 0; k < largeComps.length && drawnLabels < MAX_COMP_LABELS; k++) {
          const idx = largeComps[k];
          if (compStamp[idx] === sid) continue;
          compStamp[idx] = sid;
          visitLabelComp(comps[idx]);
        }
      } else {
        for (let k = 0; k < comps.length && drawnLabels < MAX_COMP_LABELS; k++) {
          visitLabelComp(comps[k]);
        }
      }
    }

    // 6b. Hovered & selected components + selected pin rings/badges (always sharp)
    const specialRefs = new Set(selCompSet);
    if (state.hoverPcb && state.hoverPcb.type === 'comp' && state.hoverPcb.id) {
      specialRefs.add(state.hoverPcb.id);
    }
    for (const ref of specialRefs) {
      const c = ownGet(compByRef, ref);
      if (!c) continue;
      if (c.side === 'top' && !compVis.top) continue;
      if (c.side === 'bot' && !compVis.bot) continue;

      const isSel = selCompSet.has(c.refdes);
      const isHov = state.hoverPcb && state.hoverPcb.type === 'comp' && state.hoverPcb.id === c.refdes;
      const pts = c.poly;
      if (pts && pts.length >= 3) {
        pcbCtx.beginPath();
        const [x0, y0] = pcbToScreen(pts[0][0], pts[0][1]);
        pcbCtx.moveTo(x0, y0);
        for (let i = 1; i < pts.length; i++) {
          const [xi, yi] = pcbToScreen(pts[i][0], pts[i][1]);
          pcbCtx.lineTo(xi, yi);
        }
        pcbCtx.closePath();
        if (isSel) {
          pcbCtx.save();
          pcbCtx.fillStyle = 'rgba(250, 204, 21, 0.32)';
          pcbCtx.strokeStyle = '#FACC15';
          pcbCtx.lineWidth = 2.6;
          pcbCtx.shadowColor = '#FACC15';
          pcbCtx.shadowBlur = 14;
          pcbCtx.fill();
          pcbCtx.stroke();
          pcbCtx.restore();
        } else if (isHov) {
          pcbCtx.fillStyle = 'rgba(56, 189, 248, 0.22)';
          pcbCtx.strokeStyle = '#38BDF8';
          pcbCtx.lineWidth = 1.8;
          pcbCtx.fill();
          pcbCtx.stroke();
        }
      }

      if (isSel && c.pins) {
        pcbCtx.save();
        pcbCtx.fillStyle = '#FEF08A';
        pcbCtx.strokeStyle = '#CA8A04';
        pcbCtx.lineWidth = 1.2;
        for (const pin of c.pins) {
          const [px, py] = pcbToScreen(pin.x, pin.y);
          pcbCtx.beginPath();
          pcbCtx.arc(px, py, Math.max(2.5, 0.12 * scale), 0, Math.PI * 2);
          pcbCtx.fill();
          pcbCtx.stroke();
        }
        pcbCtx.restore();
      }

      const selPinsForComp = selPinsByRef.get(c.refdes);
      if (selPinsForComp && selPinsForComp.length && c.pins) {
        pcbCtx.save();
        for (const sp of selPinsForComp) {
          const matchedPin = c.pins.find(p => String(p.pin) === String(sp.pin));
          if (!matchedPin) continue;
          const [px, py] = pcbToScreen(matchedPin.x, matchedPin.y);
          const pr = Math.max(7, 0.22 * scale);
          pcbCtx.fillStyle = 'rgba(236, 72, 153, 0.35)';
          pcbCtx.strokeStyle = '#F472B6';
          pcbCtx.lineWidth = 2.6;
          pcbCtx.shadowColor = '#EC4899';
          pcbCtx.shadowBlur = 12;
          pcbCtx.beginPath();
          pcbCtx.arc(px, py, pr, 0, Math.PI * 2);
          pcbCtx.fill();
          pcbCtx.stroke();
          pcbCtx.shadowBlur = 0;
          pcbCtx.fillStyle = '#FFFFFF';
          pcbCtx.beginPath();
          pcbCtx.arc(px, py, Math.max(2.2, pr * 0.28), 0, Math.PI * 2);
          pcbCtx.fill();
          const badge = `${c.refdes}.${matchedPin.pin}`;
          pcbCtx.font = '700 11px "Roboto Mono", monospace';
          pcbCtx.textAlign = 'center';
          pcbCtx.textBaseline = 'bottom';
          const tw = pcbCtx.measureText(badge).width;
          const by = py - pr - 4;
          pcbCtx.fillStyle = '#EC4899';
          pcbCtx.fillRect(px - tw * 0.5 - 4, by - 14, tw + 8, 15);
          pcbCtx.fillStyle = '#FFFFFF';
          pcbCtx.fillText(badge, px, by - 1);
        }
        pcbCtx.restore();
      }

      drawCompLabel(c, isSel, isHov);
    }

    renderPcbRulerOverlay(pcbCtx, w, h);
    drawCanvasWatermark(pcbCtx, w, h, true);
    clearPcbStallWatchdog();
    } catch (err) {
      console.error('[xprobe] PCB render error, recovering:', err);
      abortHiResJob();
      pcbCacheState.valid = false;
      if (!pcbSafeMode) {
        pcbSafeMode = true;
        setTimeout(() => {
          try { renderPcb(); } catch (_) {}
          pcbSafeMode = false;
        }, 60);
      }
    } finally {
      pcbCtx.restore();
    }
  }

  function renderAll() {
    renderSchematic();
    renderPcb();
    request3dRender();
  }

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => { renderAll(); }).catch(() => {});
  }

  // ── HIT TESTING (SPATIAL-GRID ACCELERATED) ──────────────────────────
  function hitTestSchematic(mx, my) {
    const img = state.activeImg;
    const pg = CP_DATA?.schematic?.pages?.[state.pageIdx];
    if (!img || !pg) return null;
    const iw = getImgW(img) * state.schCam.scale;
    const ih = getImgH(img) * state.schCam.scale;
    if (!iw || !ih) return null;
    const nx = (mx - state.schCam.x) / iw;
    const ny = (my - state.schCam.y) / ih;
    if (nx < 0 || ny < 0 || nx > 1 || ny > 1) return null;

    ensureSchPageIndex(pg);

    // 1. Component pins (spatial-grid query)
    if (state.schFilter.symbols && pg.pins && pg.pins.length && pg._schPinGrid) {
      const rxTol = 8 / iw;
      const ryTol = 8 / ih;
      const cx0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((nx - rxTol) * SCH_GRID_N)));
      const cx1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((nx + rxTol) * SCH_GRID_N)));
      const cy0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((ny - ryTol) * SCH_GRID_N)));
      const cy1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((ny + ryTol) * SCH_GRID_N)));
      let bestPin = null;
      let bestPinD = 7.0;
      for (let cy = cy0; cy <= cy1; cy++) {
        const row = cy * SCH_GRID_N;
        for (let cx = cx0; cx <= cx1; cx++) {
          const cell = pg._schPinGrid[row + cx];
          if (!cell) continue;
          for (let k = 0; k < cell.length; k++) {
            const pn = cell[k];
            const tx = state.schCam.x + pn.x * iw;
            const ty = state.schCam.y + pn.y * ih;
            const bx = state.schCam.x + pn.bx * iw;
            const by = state.schCam.y + pn.by * ih;
            const d = pointToSegDist(mx, my, bx, by, tx, ty);
            if (d < bestPinD) {
              bestPinD = d;
              bestPin = pn;
            }
          }
        }
      }
      if (bestPin) {
        return {
          k: 'p',
          id: `${bestPin.ref}.${bestPin.pin}`,
          ref: bestPin.ref,
          pin: bestPin.pin,
          port: bestPin.port || '',
          net: bestPin.net || '',
        };
      }
    }

    // 2. Text hotspots (spatial-grid query)
    let best = null;
    let bestArea = Infinity;
    const hcx = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(nx * SCH_GRID_N)));
    const hcy = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor(ny * SCH_GRID_N)));
    const checkHs = (hs) => {
      if (!isSchHotspotEnabled(hs)) return;
      const [x0, y0, x1, y1] = hs.b;
      if (nx >= x0 && nx <= x1 && ny >= y0 && ny <= y1) {
        const area = (x1 - x0) * (y1 - y0);
        if (area < bestArea) {
          bestArea = area;
          best = hs;
        }
      }
    };
    const hsCell = pg._schHsGrid ? pg._schHsGrid[hcy * SCH_GRID_N + hcx] : pg.hotspots;
    if (hsCell) {
      for (let k = 0; k < hsCell.length; k++) checkHs(hsCell[k]);
    }
    if (pg._schHsLarge) {
      for (let k = 0; k < pg._schHsLarge.length; k++) checkHs(pg._schHsLarge[k]);
    }
    if (best) return best;

    // 3. Drawn schematic wire traces (spatial-grid query)
    if (state.schFilter.wires && pg._schWireGrid) {
      const rxTol = 8 / iw;
      const ryTol = 8 / ih;
      const cx0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((nx - rxTol) * SCH_GRID_N)));
      const cx1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((nx + rxTol) * SCH_GRID_N)));
      const cy0 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((ny - ryTol) * SCH_GRID_N)));
      const cy1 = Math.max(0, Math.min(SCH_GRID_N - 1, Math.floor((ny + ryTol) * SCH_GRID_N)));
      let bestNet = null;
      let bestWireD = 6.5;
      const checkWireItem = (item) => {
        const s = item.s;
        const sx1 = state.schCam.x + s[0] * iw;
        const sy1 = state.schCam.y + s[1] * ih;
        const sx2 = state.schCam.x + s[2] * iw;
        const sy2 = state.schCam.y + s[3] * ih;
        const d = pointToSegDist(mx, my, sx1, sy1, sx2, sy2);
        if (d < bestWireD) {
          bestWireD = d;
          bestNet = item.net;
        }
      };
      for (let cy = cy0; cy <= cy1; cy++) {
        const row = cy * SCH_GRID_N;
        for (let cx = cx0; cx <= cx1; cx++) {
          const cell = pg._schWireGrid[row + cx];
          if (!cell) continue;
          for (let k = 0; k < cell.length; k++) checkWireItem(cell[k]);
        }
      }
      if (pg._schWireLarge) {
        for (let k = 0; k < pg._schWireLarge.length; k++) checkWireItem(pg._schWireLarge[k]);
      }
      if (bestNet) {
        return { k: 'n', id: bestNet, fromWire: true };
      }
    }

    return null;
  }

  function findComponentAt(px, py) {
    const compVis = getCompVisibility();
    if (!compVis.top && !compVis.bot) return null;
    const comps = CP_DATA.pcb.components || [];
    let best = null;
    let bestArea = Infinity;
    const checkComp = (c) => {
      if (c.side === 'top' && !compVis.top) return;
      if (c.side === 'bot' && !compVis.bot) return;
      const [x0, y0, x1, y1] = c.bbox;
      if (px >= x0 && px <= x1 && py >= y0 && py <= y1) {
        const area = c._area !== undefined ? c._area : (x1 - x0) * (y1 - y0);
        if (area < bestArea) {
          bestArea = area;
          best = c;
        }
      }
    };
    if (compGrid) {
      const [cx, cy] = getCellRange(px, py, px, py);
      const cell = compGrid[cy * PCB_GRID_N + cx];
      if (cell) {
        for (let k = 0; k < cell.length; k++) checkComp(comps[cell[k]]);
      }
      for (let k = 0; k < largeComps.length; k++) checkComp(comps[largeComps[k]]);
    } else {
      for (const c of comps) checkComp(c);
    }
    return best;
  }

  function pointInPolygon(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1];
      const xj = pts[j][0], yj = pts[j][1];
      if (((yi > py) !== (yj > py)) && (px < (xj - xi) * (py - yi) / ((yj - yi) || 1e-12) + xi)) {
        inside = !inside;
      }
    }
    return inside;
  }

  function hitTestPcb(mx, my) {
    if (!CP_DATA) return null;
    const [px, py] = screenToPcb(mx, my);
    const tol = 8 / state.pcbCam.scale;
    const activeLyr = layerByName[state.activeLayer];
    const nets = CP_DATA.pcb.nets || [];
    const activeVis = activeLyr && state.layerVis[activeLyr.name] !== false;

    const queryPadLayer = (lyr, wantVia, isDrill) => {
      const pads = lyr.pads;
      if (!pads || !pads.length) return null;
      const padSearch = tol * 0.35 + (lyr._maxPadR || 0.5);
      const [cx0, cy0, cx1, cy1] = getCellRange(px - padSearch, py - padSearch, px + padSearch, py + padSearch);
      const stampArr = lyr._padStamp;
      const sid = ++lyr._padStampId;
      const checkPad = (p) => {
        const isVia = isDrill || (p[7] === 1);
        if (wantVia ? !isVia : isVia) return null;
        const nidx = p[6];
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$' || !isNetVisibleFast(nidx)) return null;
        const r = Math.max(p[3], p[4]) * 0.5 + tol * 0.35;
        if (Math.hypot(px - p[0], py - p[1]) <= r) return p;
        return null;
      };
      if (lyr._padGrid && stampArr) {
        for (let cy = cy0; cy <= cy1; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = cx0; cx <= cx1; cx++) {
            const cell = lyr._padGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length; k++) {
              const idx = cell[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              const hit = checkPad(pads[idx]);
              if (hit) return hit;
            }
          }
        }
        for (let k = 0; k < lyr._largePads.length; k++) {
          const idx = lyr._largePads[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          const hit = checkPad(pads[idx]);
          if (hit) return hit;
        }
      } else {
        for (const p of pads) {
          const hit = checkPad(p);
          if (hit) return hit;
        }
      }
      return null;
    };

    // 1. Vias
    if (state.pcbFilter.vias && state.objects.vias) {
      const viaLayers = [];
      if (activeVis) viaLayers.push(activeLyr);
      if (state.dimMode !== 'hide') {
        (CP_DATA.pcb.layers || []).forEach(l => {
          if (l.group === 'drill' && l.name !== state.activeLayer && state.layerVis[l.name] !== false) {
            viaLayers.push(l);
          }
        });
      }
      for (const lyr of viaLayers) {
        const hitPad = queryPadLayer(lyr, true, lyr.group === 'drill');
        if (hitPad) {
          return { type: 'net', id: nets[hitPad[6]], hitKind: 'Via' };
        }
      }
    }

    // 2. Component Pads
    if (activeVis && activeLyr.group !== 'drill' && state.pcbFilter.pads && state.objects.pads) {
      const p = queryPadLayer(activeLyr, false, false);
      if (p) {
        const nidx = p[6];
        const r = Math.max(p[3], p[4]) * 0.5 + tol * 0.35;
        if (state.pcbFilter.footprints) {
          const compHit = findComponentAt(px, py);
          if (compHit) {
            let nearPin = null;
            let bestPd = Math.max(r * 1.6, 0.35);
            for (const cp of compHit.pins || []) {
              const pd = Math.hypot(cp.x - p[0], cp.y - p[1]);
              if (pd < bestPd) { bestPd = pd; nearPin = cp; }
            }
            if (nearPin) {
              return {
                type: 'pin',
                id: `${compHit.refdes}.${nearPin.pin}`,
                ref: compHit.refdes,
                pin: nearPin.pin,
                net: nets[nidx],
                hitKind: 'Pin',
              };
            }
            return { type: 'comp', id: compHit.refdes, net: nets[nidx], hitKind: 'Pad' };
          }
        }
        return { type: 'net', id: nets[nidx], hitKind: 'Pad' };
      }
    }

    // 3. Tracks (spatial-grid query)
    if (activeVis && state.pcbFilter.tracks && state.objects.tracks && activeLyr.lines && activeLyr.lines.length) {
      const lines = activeLyr.lines;
      const lineSearch = tol * 0.5 + (activeLyr._maxLineHalfW || 0.25);
      const [cx0, cy0, cx1, cy1] = getCellRange(px - lineSearch, py - lineSearch, px + lineSearch, py + lineSearch);
      const checkSeg = (seg) => {
        const nidx = seg[5];
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$' || !isNetVisibleFast(nidx)) return false;
        return pointToSegDist(px, py, seg[0], seg[1], seg[2], seg[3]) <= seg[4] * 0.5 + tol * 0.5;
      };
      if (activeLyr._lineGrid && activeLyr._lineStamp) {
        const stampArr = activeLyr._lineStamp;
        const sid = ++activeLyr._lineStampId;
        for (let cy = cy0; cy <= cy1; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = cx0; cx <= cx1; cx++) {
            const cell = activeLyr._lineGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length; k++) {
              const idx = cell[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              if (checkSeg(lines[idx])) return { type: 'net', id: nets[lines[idx][5]], hitKind: 'Track' };
            }
          }
        }
        for (let k = 0; k < activeLyr._largeLines.length; k++) {
          const idx = activeLyr._largeLines[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          if (checkSeg(lines[idx])) return { type: 'net', id: nets[lines[idx][5]], hitKind: 'Track' };
        }
      } else {
        for (const seg of lines) {
          if (checkSeg(seg)) return { type: 'net', id: nets[seg[5]], hitKind: 'Track' };
        }
      }
    }

    // 4. Footprints
    if (state.pcbFilter.footprints) {
      const compHit = findComponentAt(px, py);
      if (compHit) return { type: 'comp', id: compHit.refdes, hitKind: 'Footprint' };
    }

    // 5. Zones (spatial-grid query + bbox check)
    if (activeVis && state.pcbFilter.zones && state.objects.zones && activeLyr.polys && activeLyr.polys.length) {
      const polys = activeLyr.polys;
      const checkPoly = (poly) => {
        const nidx = poly.n;
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$' || !isNetVisibleFast(nidx)) return false;
        const bb = poly._bbox;
        if (bb && (px < bb[0] || px > bb[2] || py < bb[1] || py > bb[3])) return false;
        let inside = false;
        for (const contour of poly.c) {
          if (contour.pts && contour.pts.length >= 3 && pointInPolygon(px, py, contour.pts)) {
            inside = contour.i === 1 ? !inside : false;
          }
        }
        return inside;
      };
      if (activeLyr._polyGrid && activeLyr._polyStamp) {
        const [cx, cy] = getCellRange(px, py, px, py);
        const stampArr = activeLyr._polyStamp;
        const sid = ++activeLyr._polyStampId;
        const cell = activeLyr._polyGrid[cy * PCB_GRID_N + cx];
        if (cell) {
          for (let k = 0; k < cell.length; k++) {
            const idx = cell[k];
            if (stampArr[idx] === sid) continue;
            stampArr[idx] = sid;
            if (checkPoly(polys[idx])) return { type: 'net', id: nets[polys[idx].n], hitKind: 'Zone' };
          }
        }
        for (let k = 0; k < activeLyr._largePolys.length; k++) {
          const idx = activeLyr._largePolys[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          if (checkPoly(polys[idx])) return { type: 'net', id: nets[polys[idx].n], hitKind: 'Zone' };
        }
      } else {
        for (const poly of polys) {
          if (checkPoly(poly)) return { type: 'net', id: nets[poly.n], hitKind: 'Zone' };
        }
      }
    }

    return null;
  }

  function pointToSegDist(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1, dy = y2 - y1;
    const l2 = dx * dx + dy * dy;
    if (l2 === 0) return Math.hypot(px - x1, py - y1);
    const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / l2));
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
  }

  // ── PAN / ZOOM / TOUCH GESTURE BINDINGS (rAF-COALESCED) ─────────────
  function bindPanZoom(vp, canvas, cam, onMove, onClick, scheduleRenderFn, isPcb, fitFn, onLongPress) {
    const activePointers = new Map();
    let dragging = false;
    let moved = false;
    let wasMultiTouch = false;
    let sx = 0, sy = 0, cx0 = 0, cy0 = 0;
    let prevMidX = 0, prevMidY = 0, prevPinchDist = 0;
    let hoverRafId = 0;
    let pendingHoverX = -9999;
    let pendingHoverY = -9999;

    // Flick inertia state
    let inertiaRafId = 0;
    let lastMoveTime = 0, lastMoveX = 0, lastMoveY = 0;
    let velX = 0, velY = 0;

    // Double-tap & long-press state (touch / pen)
    let lastTapTime = 0, lastTapX = 0, lastTapY = 0;
    let doubleTapZoomed = false;
    let longPressTimer = 0;
    let longPressTriggered = false;

    const getCachedRect = () => {
      const r = isPcb ? pcbVpRect : schVpRect;
      if (r && r.width > 0) return r;
      refreshVpRects();
      return isPcb ? pcbVpRect : schVpRect;
    };

    const stopInertia = () => {
      if (inertiaRafId) { cancelAnimationFrame(inertiaRafId); inertiaRafId = 0; }
      velX = 0; velY = 0;
    };

    const clearLongPress = () => {
      if (longPressTimer) { clearTimeout(longPressTimer); longPressTimer = 0; }
    };

    const zoomAt = (mx, my, factor) => {
      const newScale = Math.max(0.05, Math.min(400, cam.scale * factor));
      const ratio = newScale / cam.scale;
      cam.x = mx - (mx - cam.x) * ratio;
      cam.y = my - (my - cam.y) * ratio;
      cam.scale = newScale;
      if (isPcb) markPcbInteracting();
      scheduleFooterUpdate();
      scheduleRenderFn();
    };

    const getTwoPointerMetrics = (rect) => {
      const pts = Array.from(activePointers.values());
      const p1 = pts[0], p2 = pts[1];
      const midX = (p1.x + p2.x) * 0.5 - rect.left;
      const midY = (p1.y + p2.y) * 0.5 - rect.top;
      const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y);
      return { midX, midY, dist };
    };

    vp.addEventListener('pointerenter', () => refreshVpRects());

    vp.addEventListener('contextmenu', e => {
      if (longPressTriggered || activePointers.size > 0) e.preventDefault();
    });

    vp.addEventListener('wheel', e => {
      e.preventDefault();
      stopInertia();
      doubleTapZoomed = false;
      const rect = getCachedRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
      zoomAt(mx, my, factor);
    }, { passive: false });

    vp.addEventListener('pointerdown', e => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      if (e.target !== canvas && e.target !== vp) return;
      refreshVpRects();
      stopInertia();
      if (hoverRafId) { cancelAnimationFrame(hoverRafId); hoverRafId = 0; }

      activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY, pointerType: e.pointerType });
      try { vp.setPointerCapture(e.pointerId); } catch (_) {}

      if (activePointers.size === 1) {
        dragging = true;
        moved = false;
        wasMultiTouch = false;
        longPressTriggered = false;
        sx = e.clientX; sy = e.clientY;
        cx0 = cam.x; cy0 = cam.y;
        lastMoveTime = performance.now();
        lastMoveX = e.clientX; lastMoveY = e.clientY;
        velX = 0; velY = 0;

        clearLongPress();
        if (e.pointerType !== 'mouse') {
          const rect = getCachedRect();
          const mx = e.clientX - rect.left;
          const my = e.clientY - rect.top;
          longPressTimer = setTimeout(() => {
            longPressTimer = 0;
            if (!dragging || moved || activePointers.size !== 1) return;
            longPressTriggered = true;
            dragging = false;
            onMove(mx, my);
            if (onLongPress) onLongPress(mx, my, e);
          }, 480);
        }
      } else if (activePointers.size === 2) {
        clearLongPress();
        dragging = false;
        moved = true;
        wasMultiTouch = true;
        doubleTapZoomed = false;
        const rect = getCachedRect();
        const m = getTwoPointerMetrics(rect);
        prevMidX = m.midX;
        prevMidY = m.midY;
        prevPinchDist = m.dist;
      } else {
        clearLongPress();
        wasMultiTouch = true;
      }
    });

    vp.addEventListener('pointermove', e => {
      const rect = getCachedRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;

      if (activePointers.has(e.pointerId)) {
        activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY, pointerType: e.pointerType });
      }

      if (activePointers.size === 2) {
        const m = getTwoPointerMetrics(rect);
        const dMidX = m.midX - prevMidX;
        const dMidY = m.midY - prevMidY;
        cam.x += dMidX;
        cam.y += dMidY;
        if (prevPinchDist > 10 && m.dist > 10) {
          const scaleFactor = m.dist / prevPinchDist;
          const newScale = Math.max(0.05, Math.min(400, cam.scale * scaleFactor));
          const ratio = newScale / cam.scale;
          cam.x = m.midX - (m.midX - cam.x) * ratio;
          cam.y = m.midY - (m.midY - cam.y) * ratio;
          cam.scale = newScale;
        }
        prevMidX = m.midX;
        prevMidY = m.midY;
        prevPinchDist = m.dist;
        if (isPcb) markPcbInteracting();
        scheduleFooterUpdate();
        scheduleRenderFn();
        return;
      }

      if (dragging && activePointers.size === 1) {
        const dx = e.clientX - sx;
        const dy = e.clientY - sy;
        const tapThresh = e.pointerType === 'mouse' ? 4 : 7;
        if (Math.hypot(dx, dy) > tapThresh) {
          moved = true;
          clearLongPress();
        }
        if (moved) {
          const now = performance.now();
          const dt = now - lastMoveTime;
          if (dt > 4) {
            const ivx = (e.clientX - lastMoveX) / dt;
            const ivy = (e.clientY - lastMoveY) / dt;
            velX = velX * 0.45 + ivx * 0.55;
            velY = velY * 0.45 + ivy * 0.55;
            lastMoveTime = now;
            lastMoveX = e.clientX;
            lastMoveY = e.clientY;
          }
          cam.x = cx0 + dx;
          cam.y = cy0 + dy;
          if (isPcb) markPcbInteracting();
          scheduleFooterUpdate();
          scheduleRenderFn();
        }
      } else if (activePointers.size === 0 && (e.target === canvas || e.target === vp)) {
        pendingHoverX = mx;
        pendingHoverY = my;
        if (!hoverRafId) {
          hoverRafId = requestAnimationFrame(() => {
            hoverRafId = 0;
            if (!dragging && activePointers.size === 0) onMove(pendingHoverX, pendingHoverY);
          });
        }
      } else if (activePointers.size === 0) {
        if (hoverRafId) { cancelAnimationFrame(hoverRafId); hoverRafId = 0; }
        onMove(-9999, -9999);
      }
    });

    const handlePointerEnd = (e, isCancel) => {
      clearLongPress();
      const hadPointer = activePointers.delete(e.pointerId);
      try { vp.releasePointerCapture(e.pointerId); } catch (_) {}
      if (!hadPointer) return;

      if (activePointers.size === 1) {
        const rem = Array.from(activePointers.values())[0];
        dragging = true;
        moved = true;
        sx = rem.x; sy = rem.y;
        cx0 = cam.x; cy0 = cam.y;
        velX = 0; velY = 0;
        return;
      }

      if (activePointers.size > 0) return;

      const wasDragging = dragging;
      dragging = false;

      if (isCancel || longPressTriggered || wasMultiTouch) {
        if (longPressTriggered) {
          setTimeout(() => { longPressTriggered = false; }, 60);
        }
        wasMultiTouch = false;
        return;
      }

      if (!wasDragging) return;

      if (!moved) {
        const rect = getCachedRect();
        const mx = e.clientX - rect.left;
        const my = e.clientY - rect.top;
        const now = performance.now();
        const isTouchDoubleTap = e.pointerType !== 'mouse'
          && (now - lastTapTime) < 280
          && Math.hypot(e.clientX - lastTapX, e.clientY - lastTapY) < 28;
        if (isTouchDoubleTap && fitFn) {
          lastTapTime = 0;
          if (doubleTapZoomed) {
            fitFn();
            doubleTapZoomed = false;
            scheduleRenderFn();
          } else {
            zoomAt(mx, my, 2.2);
            doubleTapZoomed = true;
          }
          onMove(-9999, -9999);
          return;
        }
        lastTapTime = now;
        lastTapX = e.clientX;
        lastTapY = e.clientY;
        if (e.pointerType !== 'mouse') onMove(-9999, -9999);
        onClick(mx, my, e);
        return;
      }

      // Flick inertia when releasing a fast drag
      const speed = Math.hypot(velX, velY);
      const sinceMove = performance.now() - lastMoveTime;
      if (e.pointerType !== 'mouse' && speed > 0.25 && sinceMove < 90) {
        let prevT = performance.now();
        const stepInertia = () => {
          const now = performance.now();
          const dt = Math.min(32, now - prevT);
          prevT = now;
          cam.x += velX * dt;
          cam.y += velY * dt;
          const decay = Math.pow(0.92, dt / 16);
          velX *= decay;
          velY *= decay;
          if (isPcb) markPcbInteracting();
          scheduleFooterUpdate();
          scheduleRenderFn();
          if (Math.hypot(velX, velY) > 0.02) {
            inertiaRafId = requestAnimationFrame(stepInertia);
          } else {
            inertiaRafId = 0;
          }
        };
        inertiaRafId = requestAnimationFrame(stepInertia);
      }
    };

    vp.addEventListener('pointerup', e => handlePointerEnd(e, false));
    vp.addEventListener('pointercancel', e => handlePointerEnd(e, true));

    vp.addEventListener('pointerleave', e => {
      if (e.pointerType === 'mouse' && activePointers.size === 0) {
        dragging = false;
        if (hoverRafId) { cancelAnimationFrame(hoverRafId); hoverRafId = 0; }
        onMove(-9999, -9999);
      }
    });
  }

  bindPanZoom(
    schVp, schCanvas, state.schCam,
    (mx, my) => {
      const hit = mx < 0 ? null : hitTestSchematic(mx, my);
      const changed = (hit?.id !== state.hoverSch?.id) || (hit?.k !== state.hoverSch?.k);
      state.hoverSch = hit;
      schVp.style.cursor = hit ? 'pointer' : 'grab';
      if (hit) {
        if (hit.k === 'p') {
          const portStr = hit.port ? ` (${hit.port})` : '';
          const netStr = hit.net ? ` · Net: ${hit.net}` : ' · NC';
          schTip.textContent = `Pin: ${hit.id}${portStr}${netStr}`;
        } else if (hit.k === 'c') {
          const bom = ownGet(CP_DATA.bom, hit.id);
          const extra = bom ? ` · ${bom.value || bom.mpn || ''}` : '';
          schTip.textContent = `Component: ${hit.id}${extra}`;
        } else {
          schTip.textContent = `${hit.fromWire ? 'Net (trace)' : 'Net'}: ${hit.id}`;
        }
        schTip.style.left = `${mx + 14}px`;
        schTip.style.top = `${my + 14}px`;
        schTip.style.display = 'block';
      } else {
        schTip.style.display = 'none';
      }
      if (changed) scheduleRenderSch();
    },
    (mx, my, ev) => {
      const hit = hitTestSchematic(mx, my);
      if (hit) {
        if (hit.k === 'p') {
          selectEntity('pin', hit.id, {
            ref: hit.ref,
            pin: hit.pin,
            port: hit.port,
            net: hit.net,
            jumpSchPage: false,
            multi: !!ev.shiftKey,
          });
        } else {
          selectEntity(hit.k === 'c' ? 'comp' : 'net', hit.id, { jumpSchPage: false, multi: !!ev.shiftKey });
        }
      } else if (!ev.shiftKey) {
        clearSelection();
      }
    },
    scheduleRenderSch,
    false,
    fitSchematic,
    (mx, my, ev) => {
      const hit = hitTestSchematic(mx, my);
      if (hit) {
        if (hit.k === 'p') {
          selectEntity('pin', hit.id, {
            ref: hit.ref,
            pin: hit.pin,
            port: hit.port,
            net: hit.net,
            jumpSchPage: false,
            multi: false,
          });
        } else {
          selectEntity(hit.k === 'c' ? 'comp' : 'net', hit.id, { jumpSchPage: false, multi: false });
        }
      } else {
        const order = ['normal', 'dim', 'hide'];
        setDimMode(order[(order.indexOf(state.dimMode) + 1) % order.length]);
      }
    }
  );

  bindPanZoom(
    pcbVp, pcbCanvas, state.pcbCam,
    (mx, my) => {
      if (mx < 0) {
        state.hoverPcb = null;
        pcbTip.style.display = 'none';
        if (rulerState.pcb.active) rulerState.pcb.hover = null;
        scheduleRenderPcb();
        return;
      }
      const [px, py] = screenToPcb(mx, my);
      state.pcbCursor = { x: px, y: py };
      scheduleFooterUpdate();
      if (rulerState.pcb.active) {
        rulerState.pcb.hover = { x: px, y: py };
        state.hoverPcb = null;
        pcbVp.style.cursor = 'crosshair';
        pcbTip.style.display = 'none';
        if (rulerState.pcb.p1 && !rulerState.pcb.p2) scheduleRenderPcb();
        return;
      }
      const hit = hitTestPcb(mx, my);
      const changed = (hit?.id !== state.hoverPcb?.id) || (hit?.type !== state.hoverPcb?.type) || (hit?.hitKind !== state.hoverPcb?.hitKind);
      state.hoverPcb = hit;
      pcbVp.style.cursor = hit ? 'pointer' : 'grab';
      if (hit) {
        const sub = hit.net ? ` (pad net: ${hit.net})` : '';
        const tag = hit.hitKind ? `${hit.hitKind}: ` : (hit.type === 'comp' ? 'Component: ' : 'Net: ');
        pcbTip.textContent = `${tag}${hit.id}${sub}`;
        pcbTip.style.left = `${mx + 14}px`;
        pcbTip.style.top = `${my + 14}px`;
        pcbTip.style.display = 'block';
      } else {
        pcbTip.style.display = 'none';
      }
      if (changed) scheduleRenderPcb();
    },
    (mx, my, ev) => {
      if (rulerState.pcb.active) {
        const [px, py] = screenToPcb(mx, my);
        if (!rulerState.pcb.p1 || rulerState.pcb.p2) {
          rulerState.pcb.p1 = { x: px, y: py };
          rulerState.pcb.p2 = null;
          rulerState.pcb.hover = { x: px, y: py };
        } else {
          rulerState.pcb.p2 = { x: px, y: py };
        }
        scheduleRenderPcb();
        return;
      }
      const hit = hitTestPcb(mx, my);
      if (hit) {
        selectEntity(hit.type, hit.id, {
          ref: hit.ref,
          pin: hit.pin,
          net: hit.net,
          hitKind: hit.hitKind || '',
          jumpSchPage: true,
          multi: !!ev.shiftKey,
        });
        const caps = getDataCapabilities(CP_DATA);
        if (!caps.hasSch && (hit.type === 'comp' || hit.type === 'pin')) {
          setPcbAppTab('props');
        }
      } else if (!ev.shiftKey) {
        clearSelection();
      }
    },
    scheduleRenderPcb,
    true,
    fitPcb,
    (mx, my, ev) => {
      const hit = hitTestPcb(mx, my);
      if (hit) {
        selectEntity(hit.type, hit.id, {
          ref: hit.ref,
          pin: hit.pin,
          net: hit.net,
          jumpSchPage: true,
          multi: false,
        });
        const caps = getDataCapabilities(CP_DATA);
        if (!caps.hasSch && (hit.type === 'comp' || hit.type === 'pin')) {
          setPcbAppTab('props');
        }
      } else {
        const order = ['normal', 'dim', 'hide'];
        setDimMode(order[(order.indexOf(state.dimMode) + 1) % order.length]);
      }
    }
  );

  // ── UI CONTROLS & EVENTS ────────────────────────────────────────────
  function setDimMode(mode) {
    state.dimMode = mode;
    document.querySelectorAll('#cp-dim-radios input[name="cp-dim"]').forEach(r => { r.checked = (r.value === mode); });
    updatePcbHint();
    updateFooters();
    renderPcb();
  }
  document.querySelectorAll('#cp-dim-radios input[name="cp-dim"]').forEach(r => {
    r.addEventListener('change', () => { if (r.checked) setDimMode(r.value); });
  });

  let lastActivePane = '';
  const trackPaneActivity = (paneId, el) => {
    if (!el) return;
    el.addEventListener('pointerenter', () => { lastActivePane = paneId; });
    el.addEventListener('pointerdown', (ev) => {
      lastActivePane = paneId;
      const interactive = ev.target && ev.target.closest && ev.target.closest(
        'button, a[href], input, select, textarea, summary, [tabindex]:not(.cp-view)'
      );
      if (!interactive && typeof el.focus === 'function') {
        el.focus({ preventScroll: true });
      }
    });
    el.addEventListener('focusin', () => { lastActivePane = paneId; });
  };
  trackPaneActivity('sch', document.getElementById('cp-view-sch'));
  trackPaneActivity('pcb', document.getElementById('cp-view-pcb'));
  trackPaneActivity('3d', document.getElementById('cp-view-3d'));
  trackPaneActivity('ar', document.getElementById('cp-view-ar'));

  document.addEventListener('keydown', e => {
    if (!panel.classList.contains('active')) return;
    if (e.key === 'Escape') {
      const dsLb = document.getElementById('ds-lightbox');
      const navPanel = document.getElementById('nav-menu-panel');
      const gemSettings = document.getElementById('gem-settings-modal');
      const gemAddFiles = document.getElementById('gem-add-files-modal');
      if (dsLb && dsLb.classList.contains('open')) return;
      if (navPanel && !navPanel.hidden) return;
      if (gemSettings && gemSettings.classList.contains('open')) return;
      if (gemAddFiles && gemAddFiles.classList.contains('open')) return;
      if (rulerState.pcb.active || rulerState.v3d.active || rulerState.ar.active) {
        if (rulerState.pcb.active) setRulerActive('pcb', false);
        if (rulerState.v3d.active) setRulerActive('3d', false);
        if (rulerState.ar.active) setRulerActive('ar', false);
        return;
      }
      clearSelection();
      return;
    }
    const ae = document.activeElement;
    if (ae && (['INPUT', 'SELECT', 'TEXTAREA'].includes(ae.tagName || '') || ae.isContentEditable)) return;
    const inSidebarList = Boolean(
      ae &&
      ae.closest('#cp-sch-hierarchy, #cp-kc-layers-list, #cp-kc-nets-list, #cp-pcb-comp-list, #cp-3d-layers-list, #cp-3d-comp-list, #cp-3d-nets-list, #cp-ar-comp-list, #cp-ar-nets-list')
    );
    if (inSidebarList && !e.shiftKey && [' ', 'Enter', 'Home', 'End', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
      return;
    }
    const gemSettingsOpen = document.getElementById('gem-settings-modal')?.classList.contains('open');
    const gemAddFilesOpen = document.getElementById('gem-add-files-modal')?.classList.contains('open');
    const gemSearchOpen = document.getElementById('gem-search-modal')?.classList.contains('open');
    const gemHowtoOpen = document.getElementById('gem-howto-modal')?.classList.contains('open');
    const gemTermsOpen = document.getElementById('gem-terms-modal')?.classList.contains('open');
    const gemArSetupOpen = document.getElementById('gem-ar-setup-modal')?.classList.contains('open');
    if (gemSettingsOpen || gemAddFilesOpen || gemSearchOpen || gemHowtoOpen || gemTermsOpen || gemArSetupOpen) return;

    const isSchMounted = Boolean(schVp && !schVp.closest('#cp-view-pool') && schVp.offsetParent !== null);
    const isPcbMounted = Boolean(pcbVp && !pcbVp.closest('#cp-view-pool') && pcbVp.offsetParent !== null);
    const is3dMounted = Boolean(view3dVp && !view3dVp.closest('#cp-view-pool') && view3dVp.offsetParent !== null);
    const arVpEl = document.getElementById('cp-ar-viewport');
    const isArMounted = Boolean(arVpEl && !arVpEl.closest('#cp-view-pool') && arVpEl.offsetParent !== null);
    const isMac = /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent);
    const primaryMod = isMac ? (e.metaKey && !e.ctrlKey) : (e.ctrlKey && !e.metaKey);

    const resolveFocusedPane = () => {
      if (!ae) return '';
      const schEl = document.getElementById('cp-view-sch');
      const pcbEl = document.getElementById('cp-view-pcb');
      const v3dEl = document.getElementById('cp-view-3d');
      const arEl = document.getElementById('cp-view-ar');
      if (isSchMounted && schEl && schEl.contains(ae)) return 'sch';
      if (isPcbMounted && pcbEl && pcbEl.contains(ae)) return 'pcb';
      if (is3dMounted && v3dEl && v3dEl.contains(ae)) return '3d';
      if (isArMounted && arEl && arEl.contains(ae)) return 'ar';
      return '';
    };

    const resolveActivePane = () => {
      const focused = resolveFocusedPane();
      if (focused) return focused;
      if (lastActivePane === 'sch' && isSchMounted) return 'sch';
      if (lastActivePane === 'pcb' && isPcbMounted) return 'pcb';
      if (lastActivePane === '3d' && is3dMounted) return '3d';
      if (lastActivePane === 'ar' && isArMounted) return 'ar';
      if (is3dMounted && !isSchMounted && !isPcbMounted && !isArMounted) return '3d';
      if (isArMounted && !isSchMounted && !isPcbMounted && !is3dMounted) return 'ar';
      if (isPcbMounted && !isSchMounted) return 'pcb';
      if (isSchMounted) return 'sch';
      if (isPcbMounted) return 'pcb';
      if (is3dMounted) return '3d';
      if (isArMounted) return 'ar';
      return '';
    };

    // Ruler toggle shortcut: Cmd+Shift+M (Mac) / Ctrl+Shift+M (Windows & Linux)
    if (primaryMod && e.shiftKey && !e.altKey && e.key.toLowerCase() === 'm') {
      const ap = resolveActivePane();
      let targetMode = '';
      if (ap === 'pcb' || ap === '3d' || ap === 'ar') targetMode = ap;
      else if (isPcbMounted) targetMode = 'pcb';
      else if (is3dMounted) targetMode = '3d';
      else if (isArMounted) targetMode = 'ar';
      if (targetMode) {
        e.preventDefault();
        e.stopPropagation();
        toggleRuler(targetMode);
        return;
      }
    }

    // SolidWorks standard 3D views: Cmd+1..7 (Mac) / Ctrl+1..7 (Windows & Linux)
    if (primaryMod && !e.altKey && !e.shiftKey && is3dMounted) {
      const swViews = {
        '1': 'front',
        '2': 'back',
        '3': 'left',
        '4': 'right',
        '5': 'top',
        '6': 'bottom',
        '7': 'top-front-right',
      };
      if (swViews[e.key]) {
        e.preventDefault();
        e.stopPropagation();
        set3dViewCubeTarget(swViews[e.key]);
        return;
      }
    }

    if (e.ctrlKey || e.metaKey) return;

    const focusedPane = resolveFocusedPane();
    const activePane = resolveActivePane();

    // Non-character navigation keys stay active in all shortcut modes
    if (!e.altKey) {
      if (e.key === 'Home') {
        const fitMap = { sch: 'cp-sch-fit', pcb: 'cp-pcb-fit', '3d': 'cp-3d-fit', ar: 'cp-ar-fit' };
        const btn = document.getElementById(fitMap[activePane]);
        if (btn) { e.preventDefault(); btn.click(); return; }
      }

      // PageUp / PageDown (both SCH sheet and PCB layer supported depending on active pane)
      if (e.key === 'PageUp' || e.key === 'PageDown') {
        const dsLb = document.getElementById('ds-lightbox');
        const navPanel = document.getElementById('nav-menu-panel');
        if (dsLb && dsLb.classList.contains('open')) return;
        if (navPanel && !navPanel.hidden) return;
        const delta = e.key === 'PageDown' ? 1 : -1;
        if (isPcbMounted && (activePane === 'pcb' || !isSchMounted)) {
          const ordered = getOrderedLayers();
          if (ordered.length) { e.preventDefault(); stepPcbLayer(delta); return; }
        }
        if (isSchMounted) {
          const pages = CP_DATA?.schematic?.pages || [];
          if (pages.length) { e.preventDefault(); stepSchematicPage(delta); return; }
        }
      }

      if (e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
        if (!isSchMounted) return;
        const dsLb = document.getElementById('ds-lightbox');
        const navPanel = document.getElementById('nav-menu-panel');
        if (dsLb && dsLb.classList.contains('open')) return;
        if (navPanel && !navPanel.hidden) return;
        const pages = CP_DATA?.schematic?.pages || [];
        if (!pages.length) return;
        e.preventDefault();
        stepSchematicPage(e.key === 'ArrowRight' ? 1 : -1);
        return;
      }
      if (e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) {
        const dsLb = document.getElementById('ds-lightbox');
        const navPanel = document.getElementById('nav-menu-panel');
        if (dsLb && dsLb.classList.contains('open')) return;
        if (navPanel && !navPanel.hidden) return;
        const delta = e.key === 'ArrowDown' ? 1 : -1;
        const targetPane =
          (activePane === '3d' && is3dMounted) ? '3d'
          : (activePane === 'pcb' && isPcbMounted) ? 'pcb'
          : isPcbMounted ? 'pcb'
          : is3dMounted ? '3d'
          : '';
        if (!targetPane) return;
        if (stepSidebarSelection(targetPane, delta)) {
          e.preventDefault();
          return;
        }
      }
      if (!e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && !inSidebarList) {
        const dsLb = document.getElementById('ds-lightbox');
        const navPanel = document.getElementById('nav-menu-panel');
        if (dsLb && dsLb.classList.contains('open')) return;
        if (navPanel && !navPanel.hidden) return;
        if (ae && ae.closest && ae.closest('[role="menu"], [role="listbox"], [role="tablist"], [role="radiogroup"]')) return;
        const delta = e.key === 'ArrowDown' ? 1 : -1;
        const targetPane =
          (activePane === '3d' && is3dMounted) ? '3d'
          : (activePane === 'pcb' && isPcbMounted) ? 'pcb'
          : isPcbMounted ? 'pcb'
          : is3dMounted ? '3d'
          : '';
        if (!targetPane) return;
        if (stepSidebarContent(targetPane, delta)) {
          e.preventDefault();
          return;
        }
      }
    }

    const shortcutsApi = window.__XPROBE_SHORTCUTS__;
    const shortcutMode = shortcutsApi ? shortcutsApi.getMode() : 'standard';
    const sk = shortcutsApi ? shortcutsApi.resolveSingleKey(e) : '';
    if (!sk) return;

    // In Standard mode, pane-local single-key shortcuts are strictly scoped to the focused pane.
    const isStandardMode = shortcutMode === 'standard';
    const paneTarget = isStandardMode ? focusedPane : activePane;

    // Zoom (+ / = / -)
    if (sk === '+' || sk === '-') {
      const isIn = sk !== '-';
      const zoomMap = {
        sch: isIn ? 'cp-sch-zoom-in' : 'cp-sch-zoom-out',
        pcb: isIn ? 'cp-pcb-zoom-in' : 'cp-pcb-zoom-out',
        '3d': isIn ? 'cp-3d-zoom-in' : 'cp-3d-zoom-out',
        ar: isIn ? 'cp-ar-zoom-in' : 'cp-ar-zoom-out',
      };
      const btn = document.getElementById(zoomMap[paneTarget]);
      if (btn) { e.preventDefault(); btn.click(); return; }
    }

    // Pane-scoped conflict resolution for H (3D Pan vs PCB Inactive Layers)
    if (sk === 'h') {
      if (is3dMounted && (paneTarget === '3d' || (!isStandardMode && !isPcbMounted))) {
        e.preventDefault();
        v3d.spatialTool = 'pan';
        update3dModeButtons();
        return;
      }
      if (isPcbMounted && (paneTarget === 'pcb' || !isStandardMode)) {
        e.preventDefault();
        const order = ['normal', 'dim', 'hide'];
        setDimMode(order[(order.indexOf(state.dimMode) + 1) % order.length]);
        return;
      }
    }

    // Pane-scoped conflict resolution for F (Live AR Start/Stop vs 3D Fit)
    if (sk === 'f') {
      if (isArMounted && (paneTarget === 'ar' || (!isStandardMode && !is3dMounted)) && arFreezeBtn) {
        e.preventDefault();
        arFreezeBtn.click();
        return;
      }
      if (is3dMounted && (paneTarget === '3d' || !isStandardMode)) {
        e.preventDefault();
        document.getElementById('cp-3d-fit')?.click();
        return;
      }
    }

    // Pane-scoped conflict resolution for T (Live AR Light vs 3D Top View)
    if (sk === 't') {
      if (isArMounted && (paneTarget === 'ar' || (!isStandardMode && !is3dMounted)) && arTorchBtn) {
        e.preventDefault();
        arTorchBtn.click();
        return;
      }
      if (is3dMounted && (paneTarget === '3d' || !isStandardMode)) {
        e.preventDefault();
        set3dViewPreset('top');
        return;
      }
    }

    // 3D-specific hotkeys
    if (is3dMounted && (!isStandardMode || focusedPane === '3d')) {
      if (sk === 'i' || sk === 'p') { e.preventDefault(); set3dViewPreset('iso'); return; }
      if (sk === 'b') { e.preventDefault(); set3dViewPreset('bottom'); return; }
      if (sk === 'o') { e.preventDefault(); v3d.spatialTool = 'orbit'; update3dModeButtons(); return; }
      if (sk === 'x') {
        e.preventDefault();
        v3d.xrayActive = !v3d.xrayActive;
        v3d.tgt.xray = v3d.xrayActive ? 1 : 0;
        update3dModeButtons();
        request3dRender();
        return;
      }
      if (sk === ' ') {
        if (ae && ae !== document.getElementById('cp-view-3d') && ae.closest && ae.closest('button, a[href], summary, [role="button"], [role="tab"], [role="menuitem"], [role="menuitemradio"], [role="checkbox"], [role="switch"]')) {
          return;
        }
        if (paneTarget === '3d' || (!isStandardMode && !isSchMounted && !isPcbMounted && !isArMounted)) {
          e.preventDefault();
          set3dViewPreset('top', true);
          return;
        }
      }
    }

    // Live AR-specific hotkeys
    if (isArMounted && (!isStandardMode || focusedPane === 'ar')) {
      if (sk === 'c') {
        const capBtn = document.getElementById('ar-calib-capture');
        if (capBtn && !capBtn.disabled) { e.preventDefault(); capBtn.click(); return; }
      }
      if (sk === 'r') {
        const rstBtn = document.getElementById('ar-btn-align-reset');
        if (rstBtn) { e.preventDefault(); rstBtn.click(); return; }
      }
    }

    // PCB-specific hotkeys
    if (isPcbMounted && (!isStandardMode || focusedPane === 'pcb') && sk === 'v') {
      e.preventDefault();
      if (flipBoardChk) {
        flipBoardChk.checked = !flipBoardChk.checked;
        flipBoardChk.dispatchEvent(new Event('change'));
      }
      return;
    }
  });

  flipBoardChk.addEventListener('change', () => {
    state.flipBoard = flipBoardChk.checked;
    updateFooters();
    renderPcb();
  });

  presetsSel.addEventListener('change', () => {
    applyLayerPreset(presetsSel.value);
  });

  viewportsSel.addEventListener('change', () => {
    const val = viewportsSel.value;
    if (!val) return;
    const vps = loadSavedViewports();
    if (val === '__save__') {
      const name = prompt('Save PCB Viewport as:', `View ${Object.keys(vps).length + 1}`);
      if (name && name.trim()) {
        vps[name.trim()] = {
          pcbCam: { ...state.pcbCam },
          activeLayer: state.activeLayer,
          dimMode: state.dimMode,
          flipBoard: state.flipBoard,
        };
        saveViewportsMap(vps);
        refreshViewportsDropdown();
        viewportsSel.value = name.trim();
      } else {
        viewportsSel.value = '';
      }
      return;
    }
    if (val === '__delete__') {
      const names = Object.keys(vps);
      if (!names.length) { alert('There are no saved viewports to remove.'); viewportsSel.value = ''; return; }
      const target = prompt(`Remove which viewport?\n(${names.join(', ')})`, names[0]);
      if (target && vps[target.trim()]) {
        delete vps[target.trim()];
        saveViewportsMap(vps);
        refreshViewportsDropdown();
      }
      viewportsSel.value = '';
      return;
    }
    const vp = vps[val];
    if (vp) {
      if (vp.pcbCam) state.pcbCam = { ...vp.pcbCam };
      if (vp.dimMode) setDimMode(vp.dimMode);
      if (typeof vp.flipBoard === 'boolean') {
        state.flipBoard = vp.flipBoard;
        flipBoardChk.checked = vp.flipBoard;
      }
      if (vp.activeLayer) setActiveLayer(vp.activeLayer, { skipRender: true });
      updateFooters();
      renderPcb();
    }
  });

  function syncSelectionFilters(changedChk) {
    const k = changedChk.dataset.pf;
    if (k === 'all') {
      Object.keys(state.pcbFilter).forEach(fk => { state.pcbFilter[fk] = changedChk.checked; });
    } else {
      state.pcbFilter[k] = changedChk.checked;
    }
    const allChecked = Object.entries(state.pcbFilter).filter(([x]) => x !== 'all').every(([, v]) => v);
    ['#cp-pcb-filter', '#cp-3d-filter', '#cp-ar-filter'].forEach(sel => {
      document.querySelectorAll(`${sel} input[data-pf]`).forEach(c => {
        const fk = c.dataset.pf;
        c.checked = fk === 'all' ? allChecked : !!state.pcbFilter[fk];
      });
    });
    if (!state.pcbFilter.footprints && v3d.hoverRef) {
      v3d.hoverRef = '';
      request3dRender();
    }
    if (v3d.hoverPcbHit) {
      const hk = String(v3d.hoverPcbHit.hitKind || '').toLowerCase();
      const allowed = hk === 'via' ? state.pcbFilter.vias
        : (hk === 'pad' || hk === 'pin') ? state.pcbFilter.pads
          : hk === 'track' ? state.pcbFilter.tracks
            : hk === 'zone' ? state.pcbFilter.zones
              : hk === 'footprint' ? state.pcbFilter.footprints
                : true;
      if (!allowed) v3d.hoverPcbHit = null;
    }
  }
  document.querySelectorAll('#cp-pcb-filter input[data-pf], #cp-3d-filter input[data-pf], #cp-ar-filter input[data-pf]').forEach(chk => {
    chk.addEventListener('change', () => syncSelectionFilters(chk));
  });

  document.getElementById('cp-sch-filter').querySelectorAll('input[data-sf]').forEach(chk => {
    chk.addEventListener('change', () => {
      state.schFilter[chk.dataset.sf] = chk.checked;
      renderSchematic();
    });
  });

  if (netFilterInput) {
    netFilterInput.addEventListener('input', () => {
      if (arNetFilterInput && arNetFilterInput.value !== netFilterInput.value) arNetFilterInput.value = netFilterInput.value;
      buildKcNetsPanel();
    });
  }
  if (arNetFilterInput) {
    arNetFilterInput.addEventListener('input', () => {
      if (netFilterInput && netFilterInput.value !== arNetFilterInput.value) netFilterInput.value = arNetFilterInput.value;
      buildKcNetsPanel();
    });
  }
  document.querySelectorAll('#cp-netcolor-radios input[name="cp-netcol"]').forEach(r => {
    r.addEventListener('change', () => { if (r.checked) { state.netColorMode = r.value; renderPcb(); } });
  });
  document.querySelectorAll('#cp-netlbl-radios input[name="cp-netlbl"]').forEach(r => {
    r.addEventListener('change', () => { if (r.checked) { state.netLabelMode = r.value; renderPcb(); } });
  });

  const schSbResizer = document.getElementById('cp-sch-sb-resizer');
  const pcbSbResizer = document.getElementById('cp-pcb-sb-resizer');

  const hasResizeObs = typeof ResizeObserver === 'function';
  if (hasResizeObs) {
    const vpResizeObs = new ResizeObserver(() => {
      if (!panel.classList.contains('active')) return;
      const { schResized, pcbResized } = resizeCanvases();
      if (schResized) renderSchematic();
      if (pcbResized) {
        markPcbInteracting();
        renderPcb();
      }
      resize3dCanvas();
    });
    vpResizeObs.observe(schVp);
    vpResizeObs.observe(pcbVp);
    const vp3dObsEl = document.getElementById('cp-3d-viewport');
    if (vp3dObsEl) vpResizeObs.observe(vp3dObsEl);
  }

  function schedulePanelResize() {
    if (hasResizeObs) return;
    requestAnimationFrame(() => {
      resizeCanvases();
      renderAll();
    });
    setTimeout(() => {
      resizeCanvases();
      renderAll();
    }, 300);
  }
  // Dynamic Left/Right Panel Open/Close Material Symbols icons
  const PANEL_ICON_SVG = {
    left_open: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13 15.5v-7l3.5 3.5-3.5 3.5zM5 21q-.825 0-1.412-.587T3 19V5q0-.825.588-1.412T5 3h14q.825 0 1.413.588T21 5v14q0 .825-.587 1.413T19 21H5zm3-2V5H5v14h3zm2 0h9V5h-9v14z"/></svg>',
    left_close: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16 15.5 12.5 12 16 8.5v7zM5 21q-.825 0-1.412-.587T3 19V5q0-.825.588-1.412T5 3h14q.825 0 1.413.588T21 5v14q0 .825-.587 1.413T19 21H5zm3-2V5H5v14h3zm2 0h9V5h-9v14z"/></svg>',
    right_open: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M11 15.5 7.5 12 11 8.5v7zM5 21q-.825 0-1.412-.587T3 19V5q0-.825.588-1.412T5 3h14q.825 0 1.413.588T21 5v14q0 .825-.587 1.413T19 21H5zm9-2V5H5v14h9zm2 0h3V5h-3v14z"/></svg>',
    right_close: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 15.5v-7L11.5 12 8 15.5zM5 21q-.825 0-1.412-.587T3 19V5q0-.825.588-1.412T5 3h14q.825 0 1.413.588T21 5v14q0 .825-.587 1.413T19 21H5zm9-2V5H5v14h9zm2 0h3V5h-3v14z"/></svg>',
  };
  function syncPanelToggleIcon(btn, sidebarEl) {
    if (!btn || !sidebarEl) return;
    const isRight = Boolean(sidebarEl.closest('#cp-pane-right'));
    const isOpen = !sidebarEl.classList.contains('collapsed');
    const key = (isRight ? 'right_' : 'left_') + (isOpen ? 'close' : 'open');
    btn.innerHTML = PANEL_ICON_SVG[key];
    btn.classList.toggle('active', isOpen);
    btn.setAttribute('aria-pressed', isOpen ? 'true' : 'false');
    btn.title = `${isOpen ? 'Close' : 'Open'} ${isRight ? 'Right' : 'Left'} Panel`;
  }
  function syncAllPanelToggleIcons() {
    syncPanelToggleIcon(schPanelToggle, schSidebar);
    syncPanelToggleIcon(pcbPanelToggle, pcbSidebar);
    syncPanelToggleIcon(document.getElementById('cp-3d-panel-toggle'), document.getElementById('cp-3d-sidebar'));
    syncPanelToggleIcon(document.getElementById('cp-ar-panel-toggle'), document.getElementById('cp-ar-sidebar'));
  }

  function toggleSchSidebar(show) {
    const vis = typeof show === 'boolean' ? show : schSidebar.classList.contains('collapsed');
    schSidebar.classList.toggle('collapsed', !vis);
    if (schSbResizer) schSbResizer.hidden = !vis;
    syncPanelToggleIcon(schPanelToggle, schSidebar);
    schedulePanelResize();
  }
  function togglePcbSidebar(show) {
    const vis = typeof show === 'boolean' ? show : pcbSidebar.classList.contains('collapsed');
    pcbSidebar.classList.toggle('collapsed', !vis);
    if (pcbSbResizer) pcbSbResizer.hidden = !vis;
    syncPanelToggleIcon(pcbPanelToggle, pcbSidebar);
    schedulePanelResize();
  }
  [schSidebar, pcbSidebar].forEach(el => {
    if (!el) return;
    el.addEventListener('transitionend', e => {
      if (e.target === el && e.propertyName === 'width') {
        resizeCanvases();
        renderAll();
      }
    });
  });

  function initAccessibleSplitter(cfg) {
    const handle = cfg?.handle;
    if (!handle) return null;
    const isDisabled = typeof cfg.isDisabled === 'function' ? cfg.isDisabled : () => false;
    const getDirectionSign = typeof cfg.getDirectionSign === 'function' ? cfg.getDirectionSign : () => 1;
    const formatValueText = typeof cfg.formatValueText === 'function' ? cfg.formatValueText : (v => String(Math.round(v)));
    const step = cfg.step || 1;
    const largeStep = cfg.largeStep || step * 2;
    const tolerance = cfg.presetTolerance ?? 1;

    handle.setAttribute('role', 'separator');
    handle.setAttribute('aria-orientation', 'vertical');
    if (cfg.ariaLabel) handle.setAttribute('aria-label', cfg.ariaLabel);
    if (cfg.ariaControls) handle.setAttribute('aria-controls', cfg.ariaControls);

    // Inline single-pointer step controls revealed on focus or hover (WCAG 2.2 SC 2.5.7)
    let controlsEl = handle.querySelector('.cp-splitter-controls');
    let decBtn = null;
    let incBtn = null;
    if (!controlsEl) {
      controlsEl = document.createElement('div');
      controlsEl.className = 'cp-splitter-controls';

      decBtn = document.createElement('button');
      decBtn.type = 'button';
      decBtn.className = 'cp-splitter-step-btn';
      decBtn.textContent = '−';
      decBtn.setAttribute('aria-label', cfg.decreaseLabel || 'Decrease panel size');
      decBtn.title = cfg.decreaseLabel || 'Decrease panel size';

      incBtn = document.createElement('button');
      incBtn.type = 'button';
      incBtn.className = 'cp-splitter-step-btn';
      incBtn.textContent = '+';
      incBtn.setAttribute('aria-label', cfg.increaseLabel || 'Increase panel size');
      incBtn.title = cfg.increaseLabel || 'Increase panel size';

      controlsEl.appendChild(decBtn);
      controlsEl.appendChild(incBtn);
      handle.appendChild(controlsEl);
    } else {
      const btns = controlsEl.querySelectorAll('.cp-splitter-step-btn');
      decBtn = btns[0] || null;
      incBtn = btns[1] || null;
    }

    function syncStepButtons(clamped, bounds, handleDisabled) {
      const atMin = handleDisabled || clamped <= bounds.min + 0.05;
      const atMax = handleDisabled || clamped >= bounds.max - 0.05;
      if (decBtn) {
        if (atMin && !handleDisabled && document.activeElement === decBtn) {
          handle.focus();
        }
        decBtn.disabled = atMin;
        if (handleDisabled) decBtn.tabIndex = -1;
        else decBtn.removeAttribute('tabindex');
      }
      if (incBtn) {
        if (atMax && !handleDisabled && document.activeElement === incBtn) {
          handle.focus();
        }
        incBtn.disabled = atMax;
        if (handleDisabled) incBtn.tabIndex = -1;
        else incBtn.removeAttribute('tabindex');
      }
    }

    function syncAria(valOverride, disabledOverride) {
      const bounds = cfg.getBounds();
      const rawVal = typeof valOverride === 'number' && Number.isFinite(valOverride)
        ? valOverride
        : cfg.getValue(bounds);
      const clamped = Math.max(bounds.min, Math.min(bounds.max, rawVal));
      const rounded = Math.round(clamped);
      handle.setAttribute('aria-valuemin', String(Math.round(bounds.min)));
      handle.setAttribute('aria-valuemax', String(Math.round(bounds.max)));
      handle.setAttribute('aria-valuenow', String(rounded));
      handle.setAttribute('aria-valuetext', formatValueText(rounded));
      const handleDisabled = typeof disabledOverride === 'boolean'
        ? disabledOverride
        : (isDisabled() || handle.getAttribute('aria-disabled') === 'true');
      syncStepButtons(clamped, bounds, handleDisabled);
      return clamped;
    }

    function syncDisabledState(disabledOverride) {
      const disabled = typeof disabledOverride === 'boolean' ? disabledOverride : isDisabled();
      if (disabled) {
        if (document.activeElement && handle.contains(document.activeElement)) {
          document.activeElement.blur();
        }
        handle.removeAttribute('tabindex');
        handle.setAttribute('aria-disabled', 'true');
        if (decBtn) { decBtn.disabled = true; decBtn.tabIndex = -1; }
        if (incBtn) { incBtn.disabled = true; incBtn.tabIndex = -1; }
      } else {
        handle.setAttribute('tabindex', '0');
        handle.removeAttribute('aria-disabled');
        syncAria(undefined, false);
      }
    }

    function applyResize(targetVal, fromDrag) {
      if (isDisabled()) return;
      const bounds = cfg.getBounds();
      const clamped = Math.max(bounds.min, Math.min(bounds.max, targetVal));
      const applied = cfg.setValue(clamped, { fromDrag: Boolean(fromDrag), bounds });
      syncAria(typeof applied === 'number' ? applied : clamped);
      markPcbInteracting();
      resizeCanvases();
      scheduleRenderAll();
      if (!fromDrag) schedulePanelResize();
    }

    function cyclePresets() {
      if (isDisabled()) return;
      const bounds = cfg.getBounds();
      const presets = (cfg.getPresets ? cfg.getPresets(bounds) : [bounds.min, bounds.defaultValue, bounds.max])
        .map(v => Math.max(bounds.min, Math.min(bounds.max, Math.round(v))))
        .filter((v, idx, arr) => idx === 0 || Math.abs(v - arr[idx - 1]) > tolerance);
      if (!presets.length) return;
      const cur = cfg.getValue(bounds);
      let next = presets.find(p => p > cur + tolerance);
      if (next === undefined) next = presets[0];
      applyResize(next, false);
    }

    [decBtn, incBtn].forEach((btn, idx) => {
      if (!btn) return;
      const dir = idx === 0 ? -1 : 1;
      btn.addEventListener('pointerdown', e => {
        e.stopPropagation();
      });
      btn.addEventListener('click', e => {
        e.preventDefault();
        e.stopPropagation();
        if (isDisabled()) return;
        const bounds = cfg.getBounds();
        const delta = (e.shiftKey ? largeStep : step) * dir;
        applyResize(cfg.getValue(bounds) + delta, false);
      });
    });

    let dragging = false;
    let moved = false;
    let startX = 0;
    let startY = 0;
    let handledPointerUp = false;

    handle.addEventListener('pointerdown', e => {
      if (isDisabled()) return;
      if (e.button !== 0) return;
      if (controlsEl && controlsEl.contains(e.target)) return;
      dragging = true;
      moved = false;
      startX = e.clientX;
      startY = e.clientY;
      handle.classList.add('dragging');
      if (cfg.onDragStart) cfg.onDragStart();
      try { handle.setPointerCapture(e.pointerId); } catch (_) {}
      e.preventDefault();
    });

    handle.addEventListener('pointermove', e => {
      if (!dragging || isDisabled()) return;
      if (!moved && Math.hypot(e.clientX - startX, e.clientY - startY) > 4) {
        moved = true;
      }
      if (!moved) return;
      const bounds = cfg.getBounds();
      const rawVal = cfg.valueFromPointer(e, bounds);
      applyResize(rawVal, true);
    });

    const finishPointer = (e, allowClickCycle) => {
      if (!dragging) return;
      const wasMoved = moved;
      dragging = false;
      moved = false;
      handle.classList.remove('dragging');
      if (cfg.onDragEnd) cfg.onDragEnd();
      try { handle.releasePointerCapture(e.pointerId); } catch (_) {}
      if (allowClickCycle && !wasMoved && !isDisabled()) {
        handledPointerUp = true;
        cyclePresets();
        setTimeout(() => { handledPointerUp = false; }, 0);
      }
    };

    handle.addEventListener('pointerup', e => finishPointer(e, true));
    handle.addEventListener('pointercancel', e => finishPointer(e, false));

    handle.addEventListener('click', e => {
      if (e.target !== handle || isDisabled()) return;
      if (handledPointerUp) {
        handledPointerUp = false;
        return;
      }
      cyclePresets();
    });

    handle.addEventListener('keydown', e => {
      if (e.target !== handle || isDisabled()) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const bounds = cfg.getBounds();
      const cur = cfg.getValue(bounds);
      const delta = e.shiftKey ? largeStep : step;
      const sign = getDirectionSign();
      let next = null;
      if (e.key === 'ArrowLeft') {
        next = cur - delta * sign;
      } else if (e.key === 'ArrowRight') {
        next = cur + delta * sign;
      } else if (e.key === 'Home') {
        next = bounds.min;
      } else if (e.key === 'End') {
        next = bounds.max;
      } else if (e.key === 'Enter') {
        next = bounds.defaultValue;
      }
      if (next === null) return;
      e.preventDefault();
      e.stopPropagation();
      applyResize(next, false);
    });

    syncDisabledState();
    syncAria();
    window.addEventListener('resize', () => syncAria());

    return {
      syncAria,
      syncDisabledState,
      applyResize,
    };
  }

  function wireSidebarResizer(handle, sidebarEl, panelName) {
    if (!handle || !sidebarEl) return null;
    const labelName = panelName || 'sidebar panel';
    return initAccessibleSplitter({
      handle,
      ariaLabel: `Resize ${labelName}`,
      ariaControls: sidebarEl.id,
      decreaseLabel: `Narrow ${labelName}`,
      increaseLabel: `Widen ${labelName}`,
      step: 24,
      largeStep: 64,
      presetTolerance: 2,
      getBounds: () => {
        const bodyRect = sidebarEl.parentElement ? sidebarEl.parentElement.getBoundingClientRect() : { width: 0 };
        const minW = window.innerWidth <= 760 ? 210 : 256;
        const maxW = bodyRect.width > 0 ? Math.max(minW, Math.round(bodyRect.width - 140)) : Math.max(minW, 600);
        return { min: minW, max: maxW, defaultValue: minW };
      },
      getValue: (bounds) => {
        const inlineW = parseFloat(sidebarEl.style.width);
        if (Number.isFinite(inlineW) && inlineW > 0) return inlineW;
        const rectW = sidebarEl.getBoundingClientRect().width;
        if (rectW > 0) return Math.round(rectW);
        return bounds.defaultValue;
      },
      setValue: (nextW) => {
        const rounded = Math.round(nextW);
        sidebarEl.style.width = `${rounded}px`;
        sidebarEl.style.flex = `0 0 ${rounded}px`;
        return rounded;
      },
      valueFromPointer: (e) => {
        const bodyRect = sidebarEl.parentElement.getBoundingClientRect();
        const side = sidebarEl.closest('#cp-pane-right') ? 'right' : 'left';
        return side === 'left' ? (e.clientX - bodyRect.left) : (bodyRect.right - e.clientX);
      },
      getDirectionSign: () => (sidebarEl.closest('#cp-pane-right') ? -1 : 1),
      getPresets: (bounds) => {
        const narrow = bounds.min;
        const mid = Math.min(bounds.max, Math.max(bounds.min, Math.min(340, Math.round((bounds.min + bounds.max) / 2))));
        const wide = Math.min(bounds.max, Math.max(bounds.min, Math.min(460, bounds.max)));
        return [narrow, mid, wide];
      },
      formatValueText: (val) => `${val} pixels`,
      onDragStart: () => {
        sidebarEl.classList.add('resizing');
      },
      onDragEnd: () => {
        sidebarEl.classList.remove('resizing');
      },
    });
  }
  const view3dSbResizer = document.getElementById('cp-3d-sb-resizer');
  const arSbResizer = document.getElementById('cp-ar-sb-resizer');
  wireSidebarResizer(schSbResizer, schSidebar, 'Schematic Properties panel');
  wireSidebarResizer(pcbSbResizer, pcbSidebar, 'PCB Appearance panel');
  wireSidebarResizer(view3dSbResizer, document.getElementById('cp-3d-sidebar'), '3D Model Appearance panel');
  wireSidebarResizer(arSbResizer, document.getElementById('cp-ar-sidebar'), 'Live AR Appearance panel');
  schPanelToggle.addEventListener('click', () => toggleSchSidebar());
  document.getElementById('cp-sch-sb-close').addEventListener('click', () => toggleSchSidebar(false));
  pcbPanelToggle.addEventListener('click', () => togglePcbSidebar());
  document.getElementById('cp-pcb-sb-close').addEventListener('click', () => togglePcbSidebar(false));

  // ── WEBGL 3D MODEL VIEWER ENGINE (SMOOTH CAMERA, MODES & CROSS-PROBING) ──
  let view3dCanvas = document.getElementById('cp-3d-canvas');
  const view3dRulerCanvas = document.getElementById('cp-3d-ruler-canvas');
  const view3dRulerBtn = document.getElementById('cp-3d-ruler');
  const view3dVcWrap = document.getElementById('cp-3d-viewcube');
  const view3dVcSvg = document.getElementById('cp-3d-viewcube-svg');
  const view3dVcHome = document.getElementById('cp-3d-vc-home');
  const view3dVcIso = document.getElementById('cp-3d-vc-iso');
  const view3dVcTip = document.getElementById('cp-3d-vc-tip');
  const view3dTip = document.getElementById('cp-3d-tooltip');
  const view3dEmpty = document.getElementById('cp-3d-empty');
  const view3dSeg = document.getElementById('cp-3d-view-seg');
  const view3dFooter = document.getElementById('cp-3d-footer');
  const view3dXrayBtn = document.getElementById('cp-3d-xray');
  const view3dZoomInBtn = document.getElementById('cp-3d-zoom-in');
  const view3dZoomOutBtn = document.getElementById('cp-3d-zoom-out');
  const view3dFitBtn = document.getElementById('cp-3d-fit');
  const view3dPanelToggle = document.getElementById('cp-3d-panel-toggle');
  const view3dSidebar = document.getElementById('cp-3d-sidebar');
  const view3dSbClose = document.getElementById('cp-3d-sb-close');
  const view3dPropsType = document.getElementById('cp-3d-props-type');
  const view3dProps = document.getElementById('cp-3d-props');
  const view3dLayersList = document.getElementById('cp-3d-layers-list');
  const view3dResetColorsBtn = document.getElementById('cp-3d-reset-colors');
  const view3dShowAllLayersBtn = document.getElementById('cp-3d-show-all-layers');
  const view3dHideAllLayersBtn = document.getElementById('cp-3d-hide-all-layers');
  const view3dXrayChk = document.getElementById('cp-3d-xray-chk');
  const view3dShowModelWrap = document.getElementById('cp-3d-show-model-wrap');
  const view3dShowModelChk = document.getElementById('cp-3d-show-model');
  const view3dCompFilter = document.getElementById('cp-3d-comp-filter');
  const view3dCompList = document.getElementById('cp-3d-comp-list');
  const view3dNetFilter = document.getElementById('cp-3d-net-filter');
  const view3dNetsList = document.getElementById('cp-3d-nets-list');

  const view3dAppTablist = initAccessibleTablist(document.getElementById('cp-3d-app-tabs'), {
    getKey: (b) => b.dataset['3dTab'],
  });
  function set3dAppTab(target) {
    view3dAppTablist.activate(target, false);
  }
  if (view3dResetColorsBtn) {
    view3dResetColorsBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      reset3dPcbLayerColors();
    });
  }
  if (view3dShowAllLayersBtn) {
    view3dShowAllLayersBtn.addEventListener('click', () => {
      for (const e of get3dOrderedPcbLayerEntries()) v3d.pcbLayerVis[e.name] = true;
      render3dPcbLayersPanel();
      schedulePcb3dTextureRefresh(true);
    });
  }
  if (view3dHideAllLayersBtn) {
    view3dHideAllLayersBtn.addEventListener('click', () => {
      for (const e of get3dOrderedPcbLayerEntries()) v3d.pcbLayerVis[e.name] = false;
      render3dPcbLayersPanel();
      schedulePcb3dTextureRefresh(true);
    });
  }
  if (view3dXrayChk) {
    view3dXrayChk.addEventListener('change', () => {
      v3d.xrayActive = !!view3dXrayChk.checked;
      v3d.tgt.xray = v3d.xrayActive ? 1 : 0;
      update3dModeButtons();
      request3dRender();
    });
  }
  if (view3dShowModelChk) {
    view3dShowModelChk.addEventListener('change', () => {
      v3d.showModel3d = !!view3dShowModelChk.checked;
      request3dRender();
    });
  }
  const view3dOrbitBtn = document.getElementById('cp-3d-mode-orbit');
  const view3dPanBtn = document.getElementById('cp-3d-mode-pan');

  // Unit quaternion helpers for flip-free 360-degree 3D rotation
  function qNorm(q) {
    const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
    return [q[0] / l, q[1] / l, q[2] / l, q[3] / l];
  }
  function qMul(a, b) {
    return [
      a[3]*b[0] + a[0]*b[3] + a[1]*b[2] - a[2]*b[1],
      a[3]*b[1] - a[0]*b[2] + a[1]*b[3] + a[2]*b[0],
      a[3]*b[2] + a[0]*b[1] - a[1]*b[0] + a[2]*b[3],
      a[3]*b[3] - a[0]*b[0] - a[1]*b[1] - a[2]*b[2],
    ];
  }
  function qFromAxisAngle(ax, ay, az, rad) {
    const l = Math.hypot(ax, ay, az);
    if (l < 1e-9 || Math.abs(rad) < 1e-9) return [0, 0, 0, 1];
    const h = rad * 0.5, s = Math.sin(h) / l;
    return [ax * s, ay * s, az * s, Math.cos(h)];
  }
  function qSlerp(a, b, t) {
    let bx = b[0], by = b[1], bz = b[2], bw = b[3];
    let dot = a[0]*bx + a[1]*by + a[2]*bz + a[3]*bw;
    if (dot < 0) { dot = -dot; bx = -bx; by = -by; bz = -bz; bw = -bw; }
    if (dot > 0.9995) {
      return qNorm([a[0] + (bx - a[0])*t, a[1] + (by - a[1])*t, a[2] + (bz - a[2])*t, a[3] + (bw - a[3])*t]);
    }
    const theta0 = Math.acos(Math.min(1, dot));
    const sin0 = Math.sin(theta0);
    const s0 = Math.sin((1 - t) * theta0) / sin0;
    const s1 = Math.sin(t * theta0) / sin0;
    return [a[0]*s0 + bx*s1, a[1]*s0 + by*s1, a[2]*s0 + bz*s1, a[3]*s0 + bw*s1];
  }
  function qRotVec(q, v) {
    const qx = q[0], qy = q[1], qz = q[2], qw = q[3];
    const vx = v[0], vy = v[1], vz = v[2];
    const tx = 2 * (qy * vz - qz * vy);
    const ty = 2 * (qz * vx - qx * vz);
    const tz = 2 * (qx * vy - qy * vx);
    return [
      vx + qw * tx + (qy * tz - qz * ty),
      vy + qw * ty + (qz * tx - qx * tz),
      vz + qw * tz + (qx * ty - qy * tx),
    ];
  }
  function qFromBasis(rx, ry, rz) {
    const m00 = rx[0], m01 = ry[0], m02 = rz[0];
    const m10 = rx[1], m11 = ry[1], m12 = rz[1];
    const m20 = rx[2], m21 = ry[2], m22 = rz[2];
    const tr = m00 + m11 + m22;
    let qx, qy, qz, qw;
    if (tr > 0) {
      const s = Math.sqrt(tr + 1.0) * 2;
      qw = 0.25 * s;
      qx = (m21 - m12) / s;
      qy = (m02 - m20) / s;
      qz = (m10 - m01) / s;
    } else if (m00 > m11 && m00 > m22) {
      const s = Math.sqrt(1.0 + m00 - m11 - m22) * 2;
      qw = (m21 - m12) / s;
      qx = 0.25 * s;
      qy = (m01 + m10) / s;
      qz = (m02 + m20) / s;
    } else if (m11 > m22) {
      const s = Math.sqrt(1.0 + m11 - m00 - m22) * 2;
      qw = (m02 - m20) / s;
      qx = (m01 + m10) / s;
      qy = 0.25 * s;
      qz = (m12 + m21) / s;
    } else {
      const s = Math.sqrt(1.0 + m22 - m00 - m11) * 2;
      qw = (m10 - m01) / s;
      qx = (m02 + m20) / s;
      qy = (m12 + m21) / s;
      qz = 0.25 * s;
    }
    return qNorm([qx, qy, qz, qw]);
  }
  function qFromViewDir(dx, dy, dz) {
    const l = Math.hypot(dx, dy, dz) || 1;
    const rz = [dx / l, dy / l, dz / l];
    const up = Math.abs(rz[2]) > 0.99 ? [0, 1, 0] : [0, 0, 1];
    let rxx = up[1] * rz[2] - up[2] * rz[1];
    let rxy = up[2] * rz[0] - up[0] * rz[2];
    let rxz = up[0] * rz[1] - up[1] * rz[0];
    const rl = Math.hypot(rxx, rxy, rxz) || 1;
    rxx /= rl; rxy /= rl; rxz /= rl;
    const ryx = rz[1] * rxz - rz[2] * rxy;
    const ryy = rz[2] * rxx - rz[0] * rxz;
    const ryz = rz[0] * rxy - rz[1] * rxx;
    return qFromBasis([rxx, rxy, rxz], [ryx, ryy, ryz], rz);
  }
  const Q_TOP = [0, 0, 0, 1];
  const Q_BOT = qFromAxisAngle(0, 1, 0, Math.PI);
  const Q_ISO = qNorm(qMul(qFromAxisAngle(0, 0, 1, -0.66), qFromAxisAngle(1, 0, 0, 0.92)));
  const Q_FRONT = qFromBasis([1, 0, 0], [0, 0, 1], [0, -1, 0]);
  const Q_BACK = qFromBasis([-1, 0, 0], [0, 0, 1], [0, 1, 0]);
  const Q_RIGHT = qFromBasis([0, 1, 0], [0, 0, 1], [1, 0, 0]);
  const Q_LEFT = qFromBasis([0, -1, 0], [0, 0, 1], [-1, 0, 0]);

  const V3D_VIEWCUBE_SIDES = [
    { id: 'top',    label: 'TOP',    title: 'Top',    q: Q_TOP,   normal: [0, 0, 1],  uAxis: [1, 0, 0],  vAxis: [0, 1, 0] },
    { id: 'bottom', label: 'BOTTOM', title: 'Bottom', q: Q_BOT,   normal: [0, 0, -1], uAxis: [-1, 0, 0], vAxis: [0, 1, 0] },
    { id: 'front',  label: 'FRONT',  title: 'Front',  q: Q_FRONT, normal: [0, -1, 0], uAxis: [1, 0, 0],  vAxis: [0, 0, 1] },
    { id: 'back',   label: 'BACK',   title: 'Back',   q: Q_BACK,  normal: [0, 1, 0],  uAxis: [-1, 0, 0], vAxis: [0, 0, 1] },
    { id: 'right',  label: 'RIGHT',  title: 'Right',  q: Q_RIGHT, normal: [1, 0, 0],  uAxis: [0, 1, 0],  vAxis: [0, 0, 1] },
    { id: 'left',   label: 'LEFT',   title: 'Left',   q: Q_LEFT,  normal: [-1, 0, 0], uAxis: [0, -1, 0], vAxis: [0, 0, 1] },
  ];
  const V3D_VIEWCUBE_RIDGES = [
    { id: 'top-front',    title: 'Top · Front',    dir: [0, -1, 1] },
    { id: 'top-back',     title: 'Top · Back',     dir: [0, 1, 1] },
    { id: 'top-right',    title: 'Top · Right',    dir: [1, 0, 1] },
    { id: 'top-left',     title: 'Top · Left',     dir: [-1, 0, 1] },
    { id: 'bottom-front', title: 'Bottom · Front', dir: [0, -1, -1] },
    { id: 'bottom-back',  title: 'Bottom · Back',  dir: [0, 1, -1] },
    { id: 'bottom-right', title: 'Bottom · Right', dir: [1, 0, -1] },
    { id: 'bottom-left',  title: 'Bottom · Left',  dir: [-1, 0, -1] },
    { id: 'front-right',  title: 'Front · Right',  dir: [1, -1, 0] },
    { id: 'front-left',   title: 'Front · Left',   dir: [-1, -1, 0] },
    { id: 'back-right',   title: 'Back · Right',   dir: [1, 1, 0] },
    { id: 'back-left',    title: 'Back · Left',    dir: [-1, 1, 0] },
  ].map((r) => ({ ...r, q: qFromViewDir(r.dir[0], r.dir[1], r.dir[2]) }));
  const V3D_VIEWCUBE_CORNERS = [
    { id: 'top-front-right',    title: 'Top · Front · Right',    dir: [1, -1, 1] },
    { id: 'top-front-left',     title: 'Top · Front · Left',     dir: [-1, -1, 1] },
    { id: 'top-back-right',     title: 'Top · Back · Right',     dir: [1, 1, 1] },
    { id: 'top-back-left',      title: 'Top · Back · Left',      dir: [-1, 1, 1] },
    { id: 'bottom-front-right', title: 'Bottom · Front · Right', dir: [1, -1, -1] },
    { id: 'bottom-front-left',  title: 'Bottom · Front · Left',  dir: [-1, -1, -1] },
    { id: 'bottom-back-right',  title: 'Bottom · Back · Right',  dir: [1, 1, -1] },
    { id: 'bottom-back-left',   title: 'Bottom · Back · Left',   dir: [-1, 1, -1] },
  ].map((c) => ({ ...c, q: qFromViewDir(c.dir[0], c.dir[1], c.dir[2]) }));

  const V3D_VIEWCUBE_TARGETS = Object.create(null);
  const V3D_VIEW_LABELS = { iso: 'Iso', free: 'Free' };
  for (const s of V3D_VIEWCUBE_SIDES) {
    V3D_VIEWCUBE_TARGETS[s.id] = s;
    V3D_VIEW_LABELS[s.id] = s.title;
  }
  for (const r of V3D_VIEWCUBE_RIDGES) {
    V3D_VIEWCUBE_TARGETS[r.id] = r;
    V3D_VIEW_LABELS[r.id] = r.title.replace(/ · /g, '-');
  }
  for (const c of V3D_VIEWCUBE_CORNERS) {
    V3D_VIEWCUBE_TARGETS[c.id] = c;
    V3D_VIEW_LABELS[c.id] = c.title.replace(/ · /g, '-');
  }

  const _v3dViewMat = new Float32Array(16);
  const _v3dProjMat = new Float32Array(16);
  const _v3dMvpMat = new Float32Array(16);
  const _v3dPMat = new Float32Array(16);
  const _v3dOMat = new Float32Array(16);
  const _v3dInvMat = new Float32Array(16);
  const _v3dBoxVerts = new Float32Array(72);

  const V3D_BOARD_KEY = '__pcb_board__';
  const V3D_VG_COLORS = {
    board: '#b8a46e',
    mask: '#1d5a2c',
    copperTop: '#d1a85a',
    copperBot: '#d1a85a',
    innerPalette: ['#c27a45', '#b56838', '#cf8a55', '#a65c30', '#d4945a', '#9c562c'],
    silkTop: '#f4f4f2',
    silkBot: '#e6e6e2',
    paste: '#b9bcc1',
    drill: '#16181c',
    barrel: '#d2ac62',
    outline: '#eab308',
  };

  const v3d = {
    gl: null,
    prog: null,
    lineProg: null,
    texProg: null,
    loc: {},
    lineLoc: {},
    texLoc: {},
    gpuBatches: [],
    refRanges: Object.create(null),
    boxVbo: null,
    copperBatches: [], // [{ vbo, verts: Float32Array|null, color: [r,g,b,a], count }]
    copperOverlays: [], // [{ vbo, tex, z, isInner, pooled }]
    copperOverlayPool: new Map(), // zKey -> { canvas, ctx, tex, texW, texH, vbo, vboKey, gl }
    viaBarrelMesh: null, // { posBuf, normBuf, count, color }
    copperSummary: null, // { netNames, hitKind, tracks, vias, pads, zones, layers }
    pcbScene: null, // Simulated bare PCB 3D scene from CP_DATA.pcb
    pcbBuildGen: 0,
    pcbBuildRaf: 0,
    pcbLayerColors: Object.create(null),
    pcbLayerVis: Object.create(null),
    pcbActiveLayer: '',
    pcbColorsCustomized: false,
    pcbTexDirtyTimer: 0,
    copperOverlayDirty: false,
    selectionUiDirty: false,
    compListDirty: true,
    netsListDirty: true,
    contextLost: false,
    ctxListenersBound: false,
    stallTimer: 0,
    recovering: false,
    pendingInit: false,
    safeTexCap: 0,
    showModel3d: true,
    model: null,
    compMap: Object.create(null),
    selectedRefs: new Set(),
    hoverRef: '',
    hoverPcbHit: null,
    // Smooth camera & visualization state (current -> target; Top is default)
    isoActive: true,
    viewPreset: 'top', // 'iso' | 'top' | 'bottom' | 'free'
    spatialTool: 'orbit', // 'orbit' | 'pan'
    xrayActive: false,
    cur: { q: Q_TOP.slice(), dist: 120, tx: 0, ty: 0, tz: 0, ortho: 1, xray: 0 },
    tgt: { q: Q_TOP.slice(), dist: 120, tx: 0, ty: 0, tz: 0, ortho: 1, xray: 0 },
    baseDist: 120,
    radius: 40,
    rafId: 0,
    lastTs: 0,
    lastViewProj: null,
    lastInvViewProj: null,
    rulerOverlayDirty: false,
  };

  function v3dMat4Mul(a, b, out = new Float32Array(16)) {
    for (let c = 0; c < 4; c++) {
      const i = c * 4;
      const b0 = b[i], b1 = b[i + 1], b2 = b[i + 2], b3 = b[i + 3];
      out[i]     = a[0] * b0 + a[4] * b1 + a[8]  * b2 + a[12] * b3;
      out[i + 1] = a[1] * b0 + a[5] * b1 + a[9]  * b2 + a[13] * b3;
      out[i + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
      out[i + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
    }
    return out;
  }

  function v3dPerspective(fovRad, aspect, near, far, out = new Float32Array(16)) {
    const f = 1 / Math.tan(fovRad * 0.5);
    const nf = 1 / (near - far);
    out.fill(0);
    out[0] = f / aspect;
    out[5] = f;
    out[10] = (far + near) * nf;
    out[11] = -1;
    out[14] = 2 * far * near * nf;
    return out;
  }

  function v3dOrtho(halfH, aspect, near, far, out = new Float32Array(16)) {
    const halfW = halfH * aspect;
    const lr = 1 / (-halfW - halfW);
    const bt = 1 / (-halfH - halfH);
    const nf = 1 / (near - far);
    out.fill(0);
    out[0] = -2 * lr;
    out[5] = -2 * bt;
    out[10] = 2 * nf;
    out[14] = (far + near) * nf;
    out[15] = 1;
    return out;
  }

  function v3dInvertMat4(m, inv = new Float32Array(16)) {
    inv[0] = m[5]*m[10]*m[15] - m[5]*m[11]*m[14] - m[9]*m[6]*m[15] + m[9]*m[7]*m[14] + m[13]*m[6]*m[11] - m[13]*m[7]*m[10];
    inv[4] = -m[4]*m[10]*m[15] + m[4]*m[11]*m[14] + m[8]*m[6]*m[15] - m[8]*m[7]*m[14] - m[12]*m[6]*m[11] + m[12]*m[7]*m[10];
    inv[8] = m[4]*m[9]*m[15] - m[4]*m[11]*m[13] - m[8]*m[5]*m[15] + m[8]*m[7]*m[13] + m[12]*m[5]*m[11] - m[12]*m[7]*m[9];
    inv[12] = -m[4]*m[9]*m[14] + m[4]*m[10]*m[13] + m[8]*m[5]*m[14] - m[8]*m[6]*m[13] - m[12]*m[5]*m[10] + m[12]*m[6]*m[9];
    inv[1] = -m[1]*m[10]*m[15] + m[1]*m[11]*m[14] + m[9]*m[2]*m[15] - m[9]*m[3]*m[14] - m[13]*m[2]*m[11] + m[13]*m[3]*m[10];
    inv[5] = m[0]*m[10]*m[15] - m[0]*m[11]*m[14] - m[8]*m[2]*m[15] + m[8]*m[3]*m[14] + m[12]*m[2]*m[11] - m[12]*m[3]*m[10];
    inv[9] = -m[0]*m[9]*m[15] + m[0]*m[11]*m[13] + m[8]*m[1]*m[15] - m[8]*m[3]*m[13] - m[12]*m[1]*m[11] + m[12]*m[3]*m[9];
    inv[13] = m[0]*m[9]*m[14] - m[0]*m[10]*m[13] - m[8]*m[1]*m[14] + m[8]*m[2]*m[13] + m[12]*m[1]*m[10] - m[12]*m[2]*m[9];
    inv[2] = m[1]*m[6]*m[15] - m[1]*m[7]*m[14] - m[5]*m[2]*m[15] + m[5]*m[3]*m[14] + m[13]*m[2]*m[7] - m[13]*m[3]*m[6];
    inv[6] = -m[0]*m[6]*m[15] + m[0]*m[7]*m[14] + m[4]*m[2]*m[15] - m[4]*m[3]*m[14] - m[12]*m[2]*m[7] + m[12]*m[3]*m[6];
    inv[10] = m[0]*m[5]*m[15] - m[0]*m[7]*m[13] - m[4]*m[1]*m[15] + m[4]*m[3]*m[13] + m[12]*m[1]*m[7] - m[12]*m[3]*m[5];
    inv[14] = -m[0]*m[5]*m[14] + m[0]*m[6]*m[13] + m[4]*m[1]*m[14] - m[4]*m[2]*m[13] - m[12]*m[1]*m[6] + m[12]*m[2]*m[5];
    inv[3] = -m[1]*m[6]*m[11] + m[1]*m[7]*m[10] + m[5]*m[2]*m[11] - m[5]*m[3]*m[10] - m[9]*m[2]*m[7] + m[9]*m[3]*m[6];
    inv[7] = m[0]*m[6]*m[11] - m[0]*m[7]*m[10] - m[4]*m[2]*m[11] + m[4]*m[3]*m[10] + m[8]*m[2]*m[7] - m[8]*m[3]*m[6];
    inv[11] = -m[0]*m[5]*m[11] + m[0]*m[7]*m[9] + m[4]*m[1]*m[11] - m[4]*m[3]*m[9] - m[8]*m[1]*m[7] + m[8]*m[3]*m[5];
    inv[15] = m[0]*m[5]*m[10] - m[0]*m[6]*m[9] - m[4]*m[1]*m[10] + m[4]*m[2]*m[9] + m[8]*m[1]*m[6] - m[8]*m[2]*m[5];
    let det = m[0]*inv[0] + m[1]*inv[4] + m[2]*inv[8] + m[3]*inv[12];
    if (Math.abs(det) < 1e-12) return null;
    det = 1 / det;
    for (let i = 0; i < 16; i++) inv[i] *= det;
    return inv;
  }

  function is3dViewMounted() {
    return Boolean(view3dVp && !view3dVp.closest('#cp-view-pool') && view3dVp.offsetParent !== null);
  }

  function clear3dStallWatchdog() {
    if (v3d.stallTimer) {
      clearTimeout(v3d.stallTimer);
      v3d.stallTimer = 0;
    }
  }

  function arm3dStallWatchdog(reason) {
    clear3dStallWatchdog();
    v3d.stallTimer = setTimeout(() => {
      v3d.stallTimer = 0;
      if (!has3dScene() && !CP_DATA?.pcb && !CP_DATA?.model3d) return;
      recover3dViewer('stall >5s: ' + reason);
    }, 5000);
  }

  function recover3dViewer(reason) {
    if (v3d.recovering) return;
    v3d.recovering = true;
    clear3dStallWatchdog();
    console.warn('[xprobe] Recovering 3D viewer (' + reason + ')...');
    try {
      if (v3d.rafId) { cancelAnimationFrame(v3d.rafId); v3d.rafId = 0; }
      dispose3dCopperBatches();
      dispose3dPcbScene();
      if (v3d.gl && v3d.gl.isContextLost && v3d.gl.isContextLost()) {
        v3d.gl = null;
        v3d.prog = null;
        v3d.lineProg = null;
        v3d.texProg = null;
        v3d.gpuBatches = [];
        v3d.refRanges = Object.create(null);
      }
      v3d.contextLost = false;
      v3d.safeTexCap = 1024;
      if (init3dWebGL()) {
        if (CP_DATA?.pcb) buildPcb3dScene();
        v3d.copperOverlayDirty = state.selection.length > 0;
        resize3dCanvas();
        render3dFrame();
      }
    } catch (e) {
      console.error('[xprobe] 3D recovery failed:', e);
    } finally {
      v3d.recovering = false;
    }
  }

  function replace3dCanvas() {
    if (!view3dCanvas || !view3dCanvas.parentNode) return false;
    const fresh = document.createElement('canvas');
    fresh.id = 'cp-3d-canvas';
    view3dCanvas.parentNode.replaceChild(fresh, view3dCanvas);
    view3dCanvas = fresh;
    v3d.ctxListenersBound = false;
    v3d.gl = null;
    v3d.prog = null;
    v3d.lineProg = null;
    v3d.texProg = null;
    v3d.gpuBatches = [];
    v3d.refRanges = Object.create(null);
    return true;
  }

  function tryAcquireWebGLContext(canvas) {
    if (!canvas || typeof canvas.getContext !== 'function') return null;
    if (canvas.width <= 0) canvas.width = 300;
    if (canvas.height <= 0) canvas.height = 150;
    const attempts = [
      ['webgl2', { antialias: true, alpha: false, preserveDrawingBuffer: false }],
      ['webgl2', { antialias: false, alpha: false, failIfMajorPerformanceCaveat: false }],
      ['webgl2', undefined],
      ['webgl', { antialias: true, alpha: false, preserveDrawingBuffer: false }],
      ['webgl', { antialias: false, alpha: false, failIfMajorPerformanceCaveat: false }],
      ['webgl', undefined],
      ['experimental-webgl', { antialias: false, failIfMajorPerformanceCaveat: false }],
      ['experimental-webgl', undefined],
    ];
    for (const [kind, opts] of attempts) {
      try {
        const ctx = opts ? canvas.getContext(kind, opts) : canvas.getContext(kind);
        if (ctx && !(ctx.isContextLost && ctx.isContextLost())) return ctx;
      } catch (_) {}
    }
    return null;
  }

  function init3dWebGL() {
    if (v3d.gl && v3d.prog && !(v3d.gl.isContextLost && v3d.gl.isContextLost())) return true;
    if (!view3dCanvas) return false;
    let gl = tryAcquireWebGLContext(view3dCanvas);
    if (!gl && replace3dCanvas()) {
      gl = tryAcquireWebGLContext(view3dCanvas);
    }
    if (!gl) return false;
    if (!v3d.ctxListenersBound) {
      v3d.ctxListenersBound = true;
      view3dCanvas.addEventListener('webglcontextlost', (e) => {
        e.preventDefault();
        cancel3dPcbBuild();
        v3d.contextLost = true;
        arm3dStallWatchdog('webglcontextlost');
      });
      view3dCanvas.addEventListener('webglcontextrestored', () => {
        recover3dViewer('webglcontextrestored');
      });
    }
    v3d.gl = gl;
    v3d.contextLost = false;
    v3d.isWebGL2 = (typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext);
    if (!v3d.isWebGL2) {
      v3d.uintExt = gl.getExtension('OES_element_index_uint');
    }
    v3d.anisoExt = gl.getExtension('EXT_texture_filter_anisotropic') ||
                   gl.getExtension('MOZ_EXT_texture_filter_anisotropic') ||
                   gl.getExtension('WEBKIT_EXT_texture_filter_anisotropic');
    v3d.maxAniso = v3d.anisoExt ? Math.min(8, gl.getParameter(v3d.anisoExt.MAX_TEXTURE_MAX_ANISOTROPY_EXT) || 1) : 1;

    const compile = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        console.warn('[xprobe] WebGL shader compile failed:', gl.getShaderInfoLog(sh));
        gl.deleteShader(sh);
        return null;
      }
      return sh;
    };
    const link = (vsSrc, fsSrc) => {
      const vs = compile(gl.VERTEX_SHADER, vsSrc);
      const fs = compile(gl.FRAGMENT_SHADER, fsSrc);
      if (!vs || !fs) return null;
      const p = gl.createProgram();
      gl.attachShader(p, vs);
      gl.attachShader(p, fs);
      gl.linkProgram(p);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
        console.warn('[xprobe] WebGL program link failed:', gl.getProgramInfoLog(p));
        gl.deleteProgram(p);
        return null;
      }
      return p;
    };

    const vsMesh = `
      attribute vec3 aPos;
      attribute vec3 aNorm;
      attribute vec3 aVCol;
      uniform mat4 uMVP;
      uniform float uUseVCol;
      varying vec3 vNorm;
      varying vec3 vWorldPos;
      varying vec3 vCol;
      void main() {
        gl_Position = uMVP * vec4(aPos, 1.0);
        vNorm = aNorm;
        vWorldPos = aPos;
        vCol = mix(vec3(1.0), aVCol, uUseVCol);
      }
    `;
    const fsMesh = `
      precision mediump float;
      varying vec3 vNorm;
      varying vec3 vWorldPos;
      varying vec3 vCol;
      uniform vec4 uColor;
      uniform vec3 uCamPos;
      uniform float uXray;
      uniform float uHighlight;
      uniform float uDim;
      void main() {
        vec3 N = normalize(vNorm);
        if (!gl_FrontFacing) N = -N;
        vec3 V = normalize(uCamPos - vWorldPos);
        vec3 L1 = normalize(vec3(0.45, -0.55, 0.85));
        vec3 L2 = normalize(vec3(-0.65, 0.45, 0.35));
        vec3 L3 = normalize(vec3(0.0, 0.25, -0.95));
        float d1 = max(dot(N, L1), 0.0);
        float d2 = max(dot(N, L2), 0.0);
        float d3 = max(dot(N, L3), 0.0);
        vec3 H1 = normalize(L1 + V);
        float spec = pow(max(dot(N, H1), 0.0), 36.0) * 0.26;
        vec3 base = uColor.rgb * vCol;
        vec3 lit = base * (0.34 + 0.52 * d1 + 0.22 * d2 + 0.14 * d3) + vec3(spec);
        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 2.2);
        vec3 xrayCol = mix(lit * 0.55 + vec3(0.08, 0.35, 0.55) * fresnel, vec3(0.28, 0.82, 1.0), fresnel * 0.65);
        vec3 col = mix(lit, xrayCol, uXray * (1.0 - uHighlight * 0.7));
        col = mix(col, col * 0.42, uDim * (1.0 - uHighlight));
        vec3 hiCol = vec3(0.22, 0.85, 1.0) * (0.75 + 0.35 * d1) + vec3(0.18, 0.45, 0.6) * fresnel;
        col = mix(col, hiCol, uHighlight * 0.72);
        float alpha = mix(uColor.a, mix(0.16 + 0.42 * fresnel, 0.96, uHighlight), uXray);
        gl_FragColor = vec4(col, alpha);
      }
    `;
    v3d.prog = link(vsMesh, fsMesh);
    if (!v3d.prog) {
      v3d.gl = null;
      return false;
    }
    v3d.loc = {
      aPos: gl.getAttribLocation(v3d.prog, 'aPos'),
      aNorm: gl.getAttribLocation(v3d.prog, 'aNorm'),
      aVCol: gl.getAttribLocation(v3d.prog, 'aVCol'),
      uMVP: gl.getUniformLocation(v3d.prog, 'uMVP'),
      uUseVCol: gl.getUniformLocation(v3d.prog, 'uUseVCol'),
      uColor: gl.getUniformLocation(v3d.prog, 'uColor'),
      uCamPos: gl.getUniformLocation(v3d.prog, 'uCamPos'),
      uXray: gl.getUniformLocation(v3d.prog, 'uXray'),
      uHighlight: gl.getUniformLocation(v3d.prog, 'uHighlight'),
      uDim: gl.getUniformLocation(v3d.prog, 'uDim'),
    };

    const vsLine = `
      attribute vec3 aPos;
      uniform mat4 uMVP;
      void main() { gl_Position = uMVP * vec4(aPos, 1.0); }
    `;
    const fsLine = `
      precision mediump float;
      uniform vec4 uColor;
      void main() { gl_FragColor = uColor; }
    `;
    v3d.lineProg = link(vsLine, fsLine);
    if (v3d.lineProg) {
      v3d.lineLoc = {
        aPos: gl.getAttribLocation(v3d.lineProg, 'aPos'),
        uMVP: gl.getUniformLocation(v3d.lineProg, 'uMVP'),
        uColor: gl.getUniformLocation(v3d.lineProg, 'uColor'),
      };
      v3d.boxVbo = gl.createBuffer();
    }

    const vsTex = `
      attribute vec3 aPos;
      attribute vec3 aNorm;
      attribute vec2 aUV;
      uniform mat4 uMVP;
      varying vec3 vNorm;
      varying vec3 vWorldPos;
      varying vec2 vUV;
      void main() {
        gl_Position = uMVP * vec4(aPos, 1.0);
        vNorm = aNorm;
        vWorldPos = aPos;
        vUV = aUV;
      }
    `;
    const fsTex = `
      precision mediump float;
      varying vec3 vNorm;
      varying vec3 vWorldPos;
      varying vec2 vUV;
      uniform sampler2D uTex;
      uniform vec3 uCamPos;
      uniform float uAlpha;
      uniform float uXray;
      uniform float uMetallic;
      uniform float uDim;
      void main() {
        vec4 tex = texture2D(uTex, vUV);
        if (tex.a < 0.03) discard;
        vec3 N = normalize(vNorm);
        if (!gl_FrontFacing) N = -N;
        vec3 V = normalize(uCamPos - vWorldPos);
        vec3 L1 = normalize(vec3(0.45, -0.55, 0.85));
        vec3 L2 = normalize(vec3(-0.65, 0.45, 0.35));
        vec3 L3 = normalize(vec3(0.0, 0.25, -0.95));
        float d1 = max(dot(N, L1), 0.0);
        float d2 = max(dot(N, L2), 0.0);
        float d3 = max(dot(N, L3), 0.0);
        vec3 H1 = normalize(L1 + V);
        float specPow = mix(22.0, 48.0, uMetallic);
        float specAmt = mix(0.16, 0.34, uMetallic);
        float spec = pow(max(dot(N, H1), 0.0), specPow) * specAmt;
        vec3 lit = tex.rgb * (0.34 + 0.52 * d1 + 0.22 * d2 + 0.14 * d3) + vec3(spec);
        lit = mix(lit, lit * 0.55, uDim);
        float alpha = tex.a * uAlpha * mix(1.0, 0.30, uXray);
        gl_FragColor = vec4(lit, alpha);
      }
    `;
    v3d.texProg = link(vsTex, fsTex);
    if (v3d.texProg) {
      v3d.texLoc = {
        aPos: gl.getAttribLocation(v3d.texProg, 'aPos'),
        aNorm: gl.getAttribLocation(v3d.texProg, 'aNorm'),
        aUV: gl.getAttribLocation(v3d.texProg, 'aUV'),
        uMVP: gl.getUniformLocation(v3d.texProg, 'uMVP'),
        uTex: gl.getUniformLocation(v3d.texProg, 'uTex'),
        uCamPos: gl.getUniformLocation(v3d.texProg, 'uCamPos'),
        uAlpha: gl.getUniformLocation(v3d.texProg, 'uAlpha'),
        uXray: gl.getUniformLocation(v3d.texProg, 'uXray'),
        uMetallic: gl.getUniformLocation(v3d.texProg, 'uMetallic'),
        uDim: gl.getUniformLocation(v3d.texProg, 'uDim'),
      };
    }
    return true;
  }

  function releaseCanvasBacking(cv) {
    if (!cv) return;
    try {
      cv.width = 0;
      cv.height = 0;
    } catch (_) {}
  }

  function cancel3dPcbBuild() {
    v3d.pcbBuildGen = (v3d.pcbBuildGen || 0) + 1;
    if (v3d.pcbBuildRaf) {
      cancelAnimationFrame(v3d.pcbBuildRaf);
      v3d.pcbBuildRaf = 0;
    }
    if (v3d.pcbScene) v3d.pcbScene.buildPending = false;
  }

  function dispose3dCopperOverlayPool() {
    const gl = v3d.gl;
    if (v3d.copperOverlayPool && v3d.copperOverlayPool.size) {
      for (const entry of v3d.copperOverlayPool.values()) {
        if (gl && entry.gl === gl) {
          if (entry.tex) gl.deleteTexture(entry.tex);
          if (entry.vbo) gl.deleteBuffer(entry.vbo);
        }
        releaseCanvasBacking(entry.canvas);
      }
      v3d.copperOverlayPool.clear();
    }
  }

  function dispose3dCopperBatches(keepPool = false) {
    const gl = v3d.gl;
    if (gl && v3d.copperBatches.length) {
      for (const b of v3d.copperBatches) {
        if (b.vbo) gl.deleteBuffer(b.vbo);
      }
    }
    v3d.copperBatches = [];
    if (gl && v3d.copperOverlays.length) {
      for (const ov of v3d.copperOverlays) {
        if (ov.pooled) continue;
        if (ov.tex) gl.deleteTexture(ov.tex);
        if (ov.vbo) gl.deleteBuffer(ov.vbo);
      }
    }
    v3d.copperOverlays = [];
    if (!keepPool) {
      dispose3dCopperOverlayPool();
    }
    if (gl && v3d.viaBarrelMesh) {
      if (v3d.viaBarrelMesh.posBuf) gl.deleteBuffer(v3d.viaBarrelMesh.posBuf);
      if (v3d.viaBarrelMesh.normBuf) gl.deleteBuffer(v3d.viaBarrelMesh.normBuf);
    }
    v3d.viaBarrelMesh = null;
  }

  function dispose3dPcbScene() {
    cancel3dPcbBuild();
    if (v3d.pcbTexDirtyTimer) {
      clearTimeout(v3d.pcbTexDirtyTimer);
      v3d.pcbTexDirtyTimer = 0;
    }
    const sc = v3d.pcbScene;
    const gl = v3d.gl;
    if (sc && gl) {
      if (sc.topTex) gl.deleteTexture(sc.topTex);
      if (sc.botTex) gl.deleteTexture(sc.botTex);
      if (sc.topVbo) gl.deleteBuffer(sc.topVbo);
      if (sc.botVbo) gl.deleteBuffer(sc.botVbo);
      for (const sh of sc.innerSheets || []) {
        if (sh.tex) gl.deleteTexture(sh.tex);
        if (sh.vbo) gl.deleteBuffer(sh.vbo);
      }
      if (sc.edgeMesh) {
        if (sc.edgeMesh.posBuf) gl.deleteBuffer(sc.edgeMesh.posBuf);
        if (sc.edgeMesh.normBuf) gl.deleteBuffer(sc.edgeMesh.normBuf);
      }
      if (sc.barrelMesh) {
        if (sc.barrelMesh.posBuf) gl.deleteBuffer(sc.barrelMesh.posBuf);
        if (sc.barrelMesh.normBuf) gl.deleteBuffer(sc.barrelMesh.normBuf);
      }
    }
    if (sc) {
      if (sc.maskCanvases) {
        for (const cv of sc.maskCanvases.values()) releaseCanvasBacking(cv);
        sc.maskCanvases.clear();
      }
      releaseCanvasBacking(sc.scratch1);
      releaseCanvasBacking(sc.scratch2);
      releaseCanvasBacking(sc.compositeCanvas);
    }
    dispose3dCopperOverlayPool();
    v3d.pcbScene = null;
    v3d.hoverPcbHit = null;
  }

  function dispose3dGpuMeshes() {
    dispose3dCopperBatches();
    dispose3dPcbScene();
    const gl = v3d.gl;
    if (gl) {
      for (const b of v3d.gpuBatches) {
        if (b.posBuf) gl.deleteBuffer(b.posBuf);
        if (b.normBuf) gl.deleteBuffer(b.normBuf);
        if (b.colBuf) gl.deleteBuffer(b.colBuf);
        if (b.idxBuf) gl.deleteBuffer(b.idxBuf);
      }
    }
    v3d.gpuBatches = [];
    v3d.refRanges = Object.create(null);
  }

  function has3dScene() {
    return Boolean((v3d.model && v3d.gpuBatches.length) || v3d.pcbScene);
  }

  function get3dSceneBbox() {
    if (v3d.model && v3d.model.bbox) return v3d.model.bbox;
    if (v3d.pcbScene && v3d.pcbScene.bbox) return v3d.pcbScene.bbox;
    return null;
  }

  function v3dParseHex(hex) {
    const h = String(hex || '#888888').replace('#', '').trim();
    if (h.length === 3) {
      return [parseInt(h[0] + h[0], 16) || 0, parseInt(h[1] + h[1], 16) || 0, parseInt(h[2] + h[2], 16) || 0];
    }
    if (h.length >= 6) {
      return [parseInt(h.slice(0, 2), 16) || 0, parseInt(h.slice(2, 4), 16) || 0, parseInt(h.slice(4, 6), 16) || 0];
    }
    return [136, 136, 136];
  }

  function v3dHexToRgb01(hex) {
    const [r, g, b] = v3dParseHex(hex);
    return [r / 255, g / 255, b / 255];
  }

  function v3dMixHex(hexA, hexB, t) {
    const a = v3dParseHex(hexA);
    const b = v3dParseHex(hexB);
    const r = Math.round(a[0] + (b[0] - a[0]) * t);
    const g = Math.round(a[1] + (b[1] - a[1]) * t);
    const bl = Math.round(a[2] + (b[2] - a[2]) * t);
    const h2 = (n) => Math.max(0, Math.min(255, n)).toString(16).padStart(2, '0');
    return `#${h2(r)}${h2(g)}${h2(bl)}`;
  }

  function v3dIsLightHex(hex) {
    const [r, g, b] = v3dParseHex(hex);
    return (0.299 * r + 0.587 * g + 0.114 * b) > 190;
  }

  function get3dLayerRole(lyr) {
    if (!lyr) return 'other';
    if (lyr.name === V3D_BOARD_KEY) return 'board';
    const g = String(lyr.group || '').toLowerCase();
    const s = String(lyr.side || '').toLowerCase();
    const n = String(lyr.name || '').toLowerCase();
    const topName = getTopCopperName();
    const botName = getBotCopperName();
    if (g === 'copper') {
      if (lyr.name === topName || s === 'top') return 'top-copper';
      if (lyr.name === botName || s === 'bot' || s === 'bottom') return 'bot-copper';
      return 'inner-copper';
    }
    if (g === 'solder_mask') return (s === 'bot' || s === 'bottom' || /\bb[._-]|bot/.test(n)) ? 'bot-mask' : 'top-mask';
    if (g === 'silk_screen') return (s === 'bot' || s === 'bottom' || /\bb[._-]|bot/.test(n)) ? 'bot-silk' : 'top-silk';
    if (g === 'solder_paste') return (s === 'bot' || s === 'bottom' || /\bb[._-]|bot/.test(n)) ? 'bot-paste' : 'top-paste';
    if (g === 'drill') return 'drill';
    return 'other';
  }

  function getDefault3dLayerColor(lyr, innerIdx = 0) {
    const role = get3dLayerRole(lyr);
    switch (role) {
      case 'board': return V3D_VG_COLORS.board;
      case 'top-copper': return V3D_VG_COLORS.copperTop;
      case 'bot-copper': return V3D_VG_COLORS.copperBot;
      case 'inner-copper': return V3D_VG_COLORS.innerPalette[innerIdx % V3D_VG_COLORS.innerPalette.length];
      case 'top-mask':
      case 'bot-mask': return V3D_VG_COLORS.mask;
      case 'top-silk': return V3D_VG_COLORS.silkTop;
      case 'bot-silk': return V3D_VG_COLORS.silkBot;
      case 'top-paste':
      case 'bot-paste': return V3D_VG_COLORS.paste;
      case 'drill': return V3D_VG_COLORS.drill;
      default: return (lyr && /^#[0-9a-f]{6}$/i.test(lyr.color || '')) ? lyr.color : V3D_VG_COLORS.outline;
    }
  }

  function get3dOrderedPcbLayerEntries() {
    if (!CP_DATA?.pcb) return [];
    const layers = CP_DATA.pcb.layers || [];
    const ordered = [
      ...layers.filter(l => l.group === 'copper'),
      ...layers.filter(l => l.group === 'drill'),
      ...layers.filter(l => l.group !== 'copper' && l.group !== 'drill'),
    ];
    let innerIdx = 0;
    const entries = ordered.map(l => {
      const role = get3dLayerRole(l);
      const defColor = getDefault3dLayerColor(l, role === 'inner-copper' ? innerIdx++ : 0);
      return { name: l.name, label: l.label || l.name, role, defColor, lyr: l };
    });
    entries.push({
      name: V3D_BOARD_KEY,
      label: 'Board Substrate (FR-4)',
      role: 'board',
      defColor: V3D_VG_COLORS.board,
      lyr: null,
    });
    return entries;
  }

  function init3dPcbLayerDefaults() {
    v3d.pcbLayerColors = Object.create(null);
    v3d.pcbLayerVis = Object.create(null);
    v3d.pcbActiveLayer = '';
    v3d.pcbColorsCustomized = false;
    const entries = get3dOrderedPcbLayerEntries();
    for (const e of entries) {
      v3d.pcbLayerColors[e.name] = e.defColor;
      v3d.pcbLayerVis[e.name] = true;
    }
    if (entries.length) v3d.pcbActiveLayer = entries[0].name;
    if (view3dResetColorsBtn) view3dResetColorsBtn.hidden = true;
  }

  function get3dLayerColor(name, fallback = '#888888') {
    return ownGet(v3d.pcbLayerColors, name) || fallback;
  }

  function is3dLayerVis(name) {
    const v = ownGet(v3d.pcbLayerVis, name);
    return v === undefined ? true : Boolean(v);
  }

  function reset3dPcbLayerColors() {
    const entries = get3dOrderedPcbLayerEntries();
    for (const e of entries) v3d.pcbLayerColors[e.name] = e.defColor;
    v3d.pcbColorsCustomized = false;
    if (view3dResetColorsBtn) view3dResetColorsBtn.hidden = true;
    render3dPcbLayersPanel();
    schedulePcb3dTextureRefresh(true);
  }

  function render3dPcbLayersPanel() {
    if (!view3dLayersList) return;
    const focusSnap = captureSidebarListFocus(view3dLayersList);
    bindSidebarListKeyboardNav(view3dLayersList, { selectOnFocus: false });
    const entries = get3dOrderedPcbLayerEntries();
    if (!entries.length) {
      view3dLayersList.innerHTML = '<div class="cp-empty-state" role="listitem" style="padding:10px;font-size:11.5px;">No PCB file loaded.</div>';
      if (view3dResetColorsBtn) view3dResetColorsBtn.hidden = true;
      return;
    }
    if (view3dResetColorsBtn) view3dResetColorsBtn.hidden = !v3d.pcbColorsCustomized;
    view3dLayersList.innerHTML = '';

    for (const e of entries) {
      const isAct = e.name === v3d.pcbActiveLayer;
      const vis = is3dLayerVis(e.name);
      const col = get3dLayerColor(e.name, e.defColor);
      const dispName = e.name === V3D_BOARD_KEY ? 'Board (FR-4)' : e.name;

      const arrow = document.createElement('span');
      arrow.className = 'cp-kc-arrow';
      arrow.setAttribute('aria-hidden', 'true');
      arrow.textContent = isAct ? '▶' : '';

      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = dispName;

      const swLab = document.createElement('label');
      swLab.className = 'cp-kc-swatch-pick';
      swLab.style.background = col;
      swLab.title = `Change ${dispName} color`;

      const colInp = document.createElement('input');
      colInp.type = 'color';
      colInp.value = /^#[0-9a-f]{6}$/i.test(col) ? col : '#888888';
      colInp.setAttribute('aria-label', swLab.title);
      colInp.addEventListener('input', (ev) => {
        const nextCol = ev.target.value;
        v3d.pcbLayerColors[e.name] = nextCol;
        swLab.style.background = nextCol;
        v3d.pcbColorsCustomized = true;
        if (view3dResetColorsBtn) view3dResetColorsBtn.hidden = false;
        schedulePcb3dTextureRefresh(false);
      });
      swLab.appendChild(colInp);

      const eye = createVisibilityToggle(dispName, vis, () => {
        const nextVis = !is3dLayerVis(e.name);
        v3d.pcbLayerVis[e.name] = nextVis;
        schedulePcb3dTextureRefresh(true);
        return nextVis;
      });

      const { row } = createSidebarListRow({
        rowClass: 'cp-kc-layer-row',
        active: isAct,
        itemKey: e.name,
        dataset: { layer3d: e.name },
        title: e.label,
        ariaState: 'current-true',
        leadingControls: [arrow, swLab, eye],
        primaryContent: [nm],
        onActivate: () => {
          v3d.pcbActiveLayer = e.name;
          render3dPcbLayersPanel();
          request3dRender();
        },
      });
      view3dLayersList.appendChild(row);
    }
    syncSidebarListRovingTabindex(view3dLayersList, v3d.pcbActiveLayer);
    restoreSidebarListFocus(view3dLayersList, focusSnap);
  }

  function schedulePcb3dTextureRefresh(immediate = false) {
    if (!v3d.pcbScene) return;
    if (v3d.pcbTexDirtyTimer) {
      clearTimeout(v3d.pcbTexDirtyTimer);
      v3d.pcbTexDirtyTimer = 0;
    }
    const run = () => {
      v3d.pcbTexDirtyTimer = 0;
      refreshPcb3dTexturesAndColors();
      request3dRender();
    };
    if (immediate) run();
    else v3d.pcbTexDirtyTimer = setTimeout(run, 32);
  }

  function rasterizePcb3dLayerMask(lyr, texW, texH, bbox) {
    const cv = document.createElement('canvas');
    cv.width = texW;
    cv.height = texH;
    const ctx = cv.getContext('2d');
    const [xmin, ymin, xmax, ymax] = bbox;
    const bw = Math.max(1e-3, xmax - xmin);
    const bh = Math.max(1e-3, ymax - ymin);
    const sx = texW / bw;
    const sy = texH / bh;
    const scale = Math.min(sx, sy);
    const minLineW = 0.75 / scale;
    const isDrill = lyr.group === 'drill';

    ctx.save();
    ctx.setTransform(sx, 0, 0, -sy, -xmin * sx, ymax * sy);
    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = '#ffffff';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Polygons / Copper pours
    const sPolys = lyr._simplePolys;
    if (sPolys && sPolys.length) {
      for (let i = 0; i < sPolys.length; i += 512) {
        ctx.beginPath();
        const end = Math.min(sPolys.length, i + 512);
        for (let k = i; k < end; k++) {
          const pts = sPolys[k].c?.[0]?.pts;
          if (!pts || pts.length < 3) continue;
          ctx.moveTo(pts[0][0], pts[0][1]);
          for (let j = 1; j < pts.length; j++) ctx.lineTo(pts[j][0], pts[j][1]);
          ctx.closePath();
        }
        ctx.fill();
      }
    }
    const vPolys = lyr._voidPolys;
    if (vPolys && vPolys.length) {
      for (let i = 0; i < vPolys.length; i++) fillWorldPoly(ctx, vPolys[i]);
    } else if (!sPolys && lyr.polys && lyr.polys.length) {
      for (let i = 0; i < lyr.polys.length; i++) fillWorldPoly(ctx, lyr.polys[i]);
    }

    // Lines
    if (lyr._lineBuckets && lyr._lineBuckets.length) {
      for (const bucket of lyr._lineBuckets) {
        ctx.lineWidth = bucket.w > minLineW ? bucket.w : minLineW;
        const segs = bucket.segs;
        for (let i = 0; i < segs.length; i += 1024) {
          ctx.beginPath();
          const end = Math.min(segs.length, i + 1024);
          for (let k = i; k < end; k++) {
            const seg = segs[k];
            ctx.moveTo(seg[0], seg[1]);
            ctx.lineTo(seg[2], seg[3]);
          }
          ctx.stroke();
        }
      }
    } else if (lyr.lines && lyr.lines.length) {
      for (const seg of lyr.lines) {
        ctx.lineWidth = Math.max(seg[4] || 0.15, minLineW);
        ctx.beginPath();
        ctx.moveTo(seg[0], seg[1]);
        ctx.lineTo(seg[2], seg[3]);
        ctx.stroke();
      }
    }

    // Arcs
    if (lyr.arcs && lyr.arcs.length) {
      const metas = lyr._arcMeta;
      for (let i = 0; i < lyr.arcs.length; i++) {
        const arc = lyr.arcs[i];
        const m = metas ? metas[i] : null;
        if (!m) continue;
        ctx.lineWidth = Math.max(arc[7] || 0.15, minLineW);
        ctx.beginPath();
        ctx.arc(arc[4], arc[5], m.r, m.sa, m.ea, m.acw);
        ctx.stroke();
      }
    }

    // Pads & Vias / Drills
    if (isDrill) {
      if (lyr.pads && lyr.pads.length) {
        drawWorldPadsRange(ctx, lyr.pads, 0, lyr.pads.length, scale, true, true, -1e9, -1e9, 1e9, 1e9, null);
      }
    } else {
      if (lyr._nonViaPads && lyr._nonViaPads.length) {
        drawWorldPadsRange(ctx, lyr._nonViaPads, 0, lyr._nonViaPads.length, scale, false, false, -1e9, -1e9, 1e9, 1e9, null);
      }
      if (lyr._vias && lyr._vias.length) {
        drawWorldPadsRange(ctx, lyr._vias, 0, lyr._vias.length, scale, false, true, -1e9, -1e9, 1e9, 1e9, null);
      }
      if (!lyr._nonViaPads && !lyr._vias && lyr.pads && lyr.pads.length) {
        drawWorldPadsRange(ctx, lyr.pads, 0, lyr.pads.length, scale, false, false, -1e9, -1e9, 1e9, 1e9, null);
      }
    }

    ctx.restore();
    return cv;
  }

  function v3dTintMask(maskCanvas, color, scratchCanvas) {
    const ctx = scratchCanvas.getContext('2d');
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;
    ctx.clearRect(0, 0, scratchCanvas.width, scratchCanvas.height);
    ctx.drawImage(maskCanvas, 0, 0);
    ctx.globalCompositeOperation = 'source-in';
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, scratchCanvas.width, scratchCanvas.height);
    ctx.globalCompositeOperation = 'source-over';
    return scratchCanvas;
  }

  function v3dClipCanvas(targetCanvas, maskCanvas, op) {
    const ctx = targetCanvas.getContext('2d');
    ctx.globalCompositeOperation = op;
    ctx.globalAlpha = 1;
    ctx.drawImage(maskCanvas, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    return targetCanvas;
  }

  function v3dApplyProfileClip(ctx, texW, texH, bbox) {
    const prof = CP_DATA?.pcb?.profile;
    if (!prof || !prof.length) return false;
    const [xmin, ymin, xmax, ymax] = bbox;
    const sx = texW / Math.max(1e-3, xmax - xmin);
    const sy = texH / Math.max(1e-3, ymax - ymin);
    ctx.save();
    ctx.setTransform(sx, 0, 0, -sy, -xmin * sx, ymax * sy);
    ctx.beginPath();
    let hasPts = false;
    for (const c of prof) {
      const pts = c.pts;
      if (!pts || pts.length < 3) continue;
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.closePath();
      hasPts = true;
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (hasPts) {
      ctx.clip('evenodd');
      return true;
    }
    ctx.restore();
    return false;
  }

  function v3dUploadCanvasTex(gl, existingTex, canvas, useMipmaps = true, reuseStorage = false) {
    const tex = existingTex || gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (existingTex && reuseStorage) {
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
    } else {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
    }
    const isPot = (n) => n > 0 && (n & (n - 1)) === 0;
    if (useMipmaps && (v3d.isWebGL2 || (isPot(canvas.width) && isPot(canvas.height)))) {
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      if (v3d.anisoExt && v3d.maxAniso > 1) {
        gl.texParameterf(gl.TEXTURE_2D, v3d.anisoExt.TEXTURE_MAX_ANISOTROPY_EXT, v3d.maxAniso);
      }
    } else {
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    }
    return tex;
  }

  function ensurePcb3dLayerMask(lyr, sc) {
    if (!lyr || !sc || !sc.maskCanvases) return null;
    let mask = sc.maskCanvases.get(lyr.name);
    if (!mask) {
      mask = rasterizePcb3dLayerMask(lyr, sc.texW, sc.texH, sc.boardBbox);
      sc.maskCanvases.set(lyr.name, mask);
    }
    return mask;
  }

  function updatePcb3dMeshColors(sc) {
    if (!sc) return;
    if (sc.edgeMesh) {
      const edgeHex = v3dMixHex(get3dLayerColor(V3D_BOARD_KEY, V3D_VG_COLORS.board), '#000000', 0.32);
      const rgb = v3dHexToRgb01(edgeHex);
      sc.edgeMesh.color = [rgb[0], rgb[1], rgb[2], 1.0];
    }
    if (sc.barrelMesh) {
      const topCu = (CP_DATA?.pcb?.layers || []).find(l => get3dLayerRole(l) === 'top-copper');
      const bHex = topCu ? get3dLayerColor(topCu.name, V3D_VG_COLORS.barrel) : V3D_VG_COLORS.barrel;
      const rgb = v3dHexToRgb01(bHex);
      sc.barrelMesh.color = [rgb[0], rgb[1], rgb[2], 1.0];
    }
  }

  function composePcb3dSideCanvas(side, sc) {
    const { texW, texH, boardBbox, maskCanvases, scratch1, scratch2 } = sc;
    let col = sc.compositeCanvas;
    if (!col) {
      col = document.createElement('canvas');
      col.width = texW;
      col.height = texH;
      sc.compositeCanvas = col;
    } else if (col.width !== texW || col.height !== texH) {
      col.width = texW;
      col.height = texH;
    }
    const c1 = col.getContext('2d');
    c1.setTransform(1, 0, 0, 1, 0, 0);
    c1.globalCompositeOperation = 'source-over';
    c1.globalAlpha = 1;
    c1.clearRect(0, 0, texW, texH);
    const layers = CP_DATA?.pcb?.layers || [];
    const wantPrefix = side === 'top' ? 'top-' : 'bot-';

    const findRole = (suffix) => layers.filter(l => get3dLayerRole(l) === (wantPrefix + suffix));
    const cuLyrs = findRole('copper').filter(l => is3dLayerVis(l.name) && maskCanvases.has(l.name));
    const maskLyrs = findRole('mask').filter(l => is3dLayerVis(l.name) && maskCanvases.has(l.name));
    const pasteLyrs = findRole('paste').filter(l => is3dLayerVis(l.name) && maskCanvases.has(l.name));
    const silkLyrs = findRole('silk').filter(l => is3dLayerVis(l.name) && maskCanvases.has(l.name));
    const drillLyrs = layers.filter(l => l.group === 'drill' && is3dLayerVis(l.name) && maskCanvases.has(l.name));

    const clipped = v3dApplyProfileClip(c1, texW, texH, boardBbox);

    // 1. FR-4 board substrate base (only fill if Board FR-4 is visible)
    if (is3dLayerVis(V3D_BOARD_KEY)) {
      c1.fillStyle = get3dLayerColor(V3D_BOARD_KEY, V3D_VG_COLORS.board);
      c1.fillRect(0, 0, texW, texH);
    }

    const maskLyr = maskLyrs[0] || null;
    const maskCanvas = maskLyr ? maskCanvases.get(maskLyr.name) : null;
    const maskOn = Boolean(maskLyr && maskCanvas);
    const maskC = maskLyr ? get3dLayerColor(maskLyr.name, V3D_VG_COLORS.mask) : V3D_VG_COLORS.mask;

    // 2. Base copper (underneath solder mask if mask is active, else exposed finish)
    for (const cu of cuLyrs) {
      const cuMask = maskCanvases.get(cu.name);
      const finishC = get3dLayerColor(cu.name, V3D_VG_COLORS.copperTop);
      c1.drawImage(v3dTintMask(cuMask, maskOn ? V3D_VG_COLORS.innerPalette[0] : finishC, scratch1), 0, 0);
    }

    // 3. Solder mask (VisualGerber realistic relief over copper + punched mask openings + gleaming exposed copper)
    if (maskOn) {
      const c2 = scratch2.getContext('2d');
      c2.globalCompositeOperation = 'source-over';
      c2.globalAlpha = 1;
      c2.clearRect(0, 0, texW, texH);
      const light = v3dIsLightHex(maskC);
      const mBase = light ? maskC : v3dMixHex(maskC, '#000000', 0.28);
      const mRelief = v3dMixHex(mBase, '#ffffff', light ? 0.0 : 0.09);
      c2.fillStyle = mBase;
      c2.fillRect(0, 0, texW, texH);
      for (const cu of cuLyrs) {
        c2.drawImage(v3dTintMask(maskCanvases.get(cu.name), mRelief, scratch1), 0, 0);
      }
      for (const ml of maskLyrs) {
        v3dClipCanvas(scratch2, maskCanvases.get(ml.name), 'destination-out');
      }
      c1.drawImage(scratch2, 0, 0);

      // Exposed copper pads through solder mask openings
      for (const cu of cuLyrs) {
        const finishC = get3dLayerColor(cu.name, V3D_VG_COLORS.copperTop);
        v3dTintMask(maskCanvases.get(cu.name), finishC, scratch1);
        v3dClipCanvas(scratch1, maskCanvas, 'destination-in');
        c1.drawImage(scratch1, 0, 0);
      }
    }

    // 4. Solder paste (if enabled)
    for (const pl of pasteLyrs) {
      const pCol = get3dLayerColor(pl.name, V3D_VG_COLORS.paste);
      c1.drawImage(v3dTintMask(maskCanvases.get(pl.name), pCol, scratch1), 0, 0);
    }

    // 5. Silkscreen (clipped out of solder mask openings, just like real fab & VisualGerber)
    for (const sl of silkLyrs) {
      const sCol = get3dLayerColor(sl.name, side === 'top' ? V3D_VG_COLORS.silkTop : V3D_VG_COLORS.silkBot);
      v3dTintMask(maskCanvases.get(sl.name), sCol, scratch1);
      if (maskOn) v3dClipCanvas(scratch1, maskCanvas, 'destination-out');
      c1.drawImage(scratch1, 0, 0);
    }

    if (clipped) c1.restore();

    // 6. Punch out drilled holes cleanly so through-holes are open in 3D
    for (const dl of drillLyrs) {
      v3dClipCanvas(col, maskCanvases.get(dl.name), 'destination-out');
    }
    return col;
  }

  function composePcb3dInnerCanvas(lyr, sc) {
    const { texW, texH, boardBbox, maskCanvases, scratch1 } = sc;
    let col = sc.compositeCanvas;
    if (!col) {
      col = document.createElement('canvas');
      col.width = texW;
      col.height = texH;
      sc.compositeCanvas = col;
    } else if (col.width !== texW || col.height !== texH) {
      col.width = texW;
      col.height = texH;
    }
    const c1 = col.getContext('2d');
    c1.setTransform(1, 0, 0, 1, 0, 0);
    c1.globalCompositeOperation = 'source-over';
    c1.globalAlpha = 1;
    c1.clearRect(0, 0, texW, texH);
    const mask = maskCanvases.get(lyr.name);
    if (!mask) return col;
    const clipped = v3dApplyProfileClip(c1, texW, texH, boardBbox);
    c1.drawImage(v3dTintMask(mask, get3dLayerColor(lyr.name, V3D_VG_COLORS.innerPalette[0]), scratch1), 0, 0);
    if (clipped) c1.restore();
    const layers = CP_DATA?.pcb?.layers || [];
    for (const dl of layers) {
      if (dl.group === 'drill' && is3dLayerVis(dl.name) && maskCanvases.has(dl.name)) {
        v3dClipCanvas(col, maskCanvases.get(dl.name), 'destination-out');
      }
    }
    return col;
  }

  function refreshPcb3dTexturesAndColors() {
    const sc = v3d.pcbScene;
    const gl = v3d.gl;
    if (!sc || !gl || v3d.contextLost || (gl.isContextLost && gl.isContextLost())) return;
    cancel3dPcbBuild();
    const layers = CP_DATA?.pcb?.layers || [];
    for (const lyr of layers) {
      if (is3dLayerVis(lyr.name) && get3dLayerRole(lyr) !== 'other') {
        ensurePcb3dLayerMask(lyr, sc);
      }
    }
    const topCol = composePcb3dSideCanvas('top', sc);
    sc.topTex = v3dUploadCanvasTex(gl, sc.topTex, topCol, true, Boolean(sc.topTex));
    const botCol = composePcb3dSideCanvas('bottom', sc);
    sc.botTex = v3dUploadCanvasTex(gl, sc.botTex, botCol, true, Boolean(sc.botTex));
    for (const sh of sc.innerSheets) {
      if (is3dLayerVis(sh.name)) {
        ensurePcb3dLayerMask(sh.lyr, sc);
        const ic = composePcb3dInnerCanvas(sh.lyr, sc);
        sh.tex = v3dUploadCanvasTex(gl, sh.tex, ic, true, Boolean(sh.tex));
      }
    }
    updatePcb3dMeshColors(sc);
  }

  function makePcb3dQuadVbo(gl, bbox, align, z, nz) {
    const [xmin, ymin, xmax, ymax] = bbox;
    const mapXY = (x, y) => [x + align.offX, y * align.yFlip + align.offY];
    const p00 = mapXY(xmin, ymin); // UV (0, 1)
    const p10 = mapXY(xmax, ymin); // UV (1, 1)
    const p11 = mapXY(xmax, ymax); // UV (1, 0)
    const p01 = mapXY(xmin, ymax); // UV (0, 0)
    // 2 triangles, 8 floats per vertex: x, y, z, nx, ny, nz, u, v
    const verts = new Float32Array([
      p00[0], p00[1], z, 0, 0, nz, 0, 1,
      p10[0], p10[1], z, 0, 0, nz, 1, 1,
      p11[0], p11[1], z, 0, 0, nz, 1, 0,
      p00[0], p00[1], z, 0, 0, nz, 0, 1,
      p11[0], p11[1], z, 0, 0, nz, 1, 0,
      p01[0], p01[1], z, 0, 0, nz, 0, 0,
    ]);
    const vbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
    return vbo;
  }

  function buildPcb3dScene() {
    dispose3dPcbScene();
    const caps = getDataCapabilities(CP_DATA);
    if (!caps.hasPcb || !CP_DATA?.pcb) return null;
    if (!init3dWebGL() || !v3d.texProg) return null;
    const gl = v3d.gl;

    const pcb = CP_DATA.pcb;
    const bbox = pcb.bbox || [0, 0, 100, 100];
    const [xmin, ymin, xmax, ymax] = bbox;
    const bw = Math.max(1, xmax - xmin);
    const bh = Math.max(1, ymax - ymin);
    const bcx = (xmin + xmax) * 0.5;
    const bcy = (ymin + ymax) * 0.5;

    let align, zBot, zTop;
    const hasModel = Boolean(v3d.model && v3d.model.meshes && v3d.model.meshes.length);
    if (hasModel) {
      align = v3d.model.pcbAlignment || { offX: 0, offY: 0, yFlip: 1 };
      const boardMesh = v3d.model.meshes.find(m => m.isBoard);
      zBot = boardMesh ? boardMesh.bbox[2] : (v3d.model.bbox.center[2] - 0.8);
      zTop = boardMesh ? boardMesh.bbox[5] : (v3d.model.bbox.center[2] + 0.8);
      if (zTop - zBot < 0.15) {
        const zMid = (zTop + zBot) * 0.5;
        zBot = zMid - 0.8;
        zTop = zMid + 0.8;
      }
    } else {
      align = { offX: -bcx, offY: -bcy, yFlip: 1 };
      zBot = -0.8;
      zTop = 0.8;
    }
    const thick = Math.max(0.2, zTop - zBot);
    const mapXY = (x, y) => [x + align.offX, y * align.yFlip + align.offY];

    // Cap default 3D PCB texture resolution to 2048px (respecting safeTexCap and gl.MAX_TEXTURE_SIZE)
    const capLimit = v3d.safeTexCap > 0 ? Math.min(2048, v3d.safeTexCap) : 2048;
    const maxTex = Math.min(capLimit, gl.getParameter(gl.MAX_TEXTURE_SIZE) || capLimit);
    let texW, texH;
    if (bw >= bh) {
      texW = maxTex;
      texH = Math.max(64, Math.min(maxTex, Math.round(maxTex * (bh / bw))));
    } else {
      texH = maxTex;
      texW = Math.max(64, Math.min(maxTex, Math.round(maxTex * (bw / bh))));
    }

    // Lazily rasterize visible PCB layer masks across animation frames (hidden layers rasterize on demand)
    const maskCanvases = new Map();
    const layers = pcb.layers || [];

    const scratch1 = document.createElement('canvas');
    scratch1.width = texW;
    scratch1.height = texH;
    const scratch2 = document.createElement('canvas');
    scratch2.width = texW;
    scratch2.height = texH;
    const compositeCanvas = document.createElement('canvas');
    compositeCanvas.width = texW;
    compositeCanvas.height = texH;

    // Top & Bottom textured caps (offset slightly outside board mesh when enriching a 3D model)
    const capEps = hasModel ? 0.025 : 0.0;
    const topVbo = makePcb3dQuadVbo(gl, bbox, align, zTop + capEps, 1);
    const botVbo = makePcb3dQuadVbo(gl, bbox, align, zBot - capEps, -1);

    // Inner copper sheets distributed evenly inside board thickness
    const innerLyrs = layers.filter(l => get3dLayerRole(l) === 'inner-copper');
    const innerSheets = innerLyrs.map((lyr, idx) => {
      const z = zTop - thick * ((idx + 1) / (innerLyrs.length + 1));
      return {
        name: lyr.name,
        lyr,
        z,
        tex: null,
        vbo: makePcb3dQuadVbo(gl, bbox, align, z, 1),
      };
    });

    // Extruded FR-4 board edge side walls from profile contours (or bbox rectangle)
    const contours = (pcb.profile && pcb.profile.length)
      ? pcb.profile.filter(c => c.pts && c.pts.length >= 3).map(c => c.pts)
      : [[[xmin, ymin], [xmax, ymin], [xmax, ymax], [xmin, ymax]]];
    const edgePos = [];
    const edgeNorm = [];
    for (const pts of contours) {
      const n = pts.length;
      for (let i = 0; i < n; i++) {
        const [x0, y0] = mapXY(pts[i][0], pts[i][1]);
        const [x1, y1] = mapXY(pts[(i + 1) % n][0], pts[(i + 1) % n][1]);
        const dx = x1 - x0, dy = y1 - y0;
        const len = Math.hypot(dx, dy);
        if (len < 1e-5) continue;
        const nx = dy / len, ny = -dx / len;
        edgePos.push(
          x0, y0, zBot,  x1, y1, zBot,  x1, y1, zTop,
          x0, y0, zBot,  x1, y1, zTop,  x0, y0, zTop
        );
        for (let k = 0; k < 6; k++) edgeNorm.push(nx, ny, 0);
      }
    }
    let edgeMesh = null;
    if (edgePos.length >= 9) {
      const posBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(edgePos), gl.STATIC_DRAW);
      const normBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(edgeNorm), gl.STATIC_DRAW);
      edgeMesh = { posBuf, normBuf, count: edgePos.length / 3, color: [0.48, 0.43, 0.29, 1.0] };
    }

    // Plated drill barrels (capped at 4000 unique holes for smooth 60fps WebGL)
    const barrelPos = [];
    const barrelNorm = [];
    const seenHoles = new Set();
    const MAX_BARRELS = 4000;
    const B_SEGS = 12;
    let barrelCount = 0;
    for (const lyr of layers) {
      if (lyr.group !== 'drill' || !lyr.pads) continue;
      for (let i = 0; i < lyr.pads.length && barrelCount < MAX_BARRELS; i++) {
        const p = lyr.pads[i];
        const d = Math.max(p[3] || 0, p[4] || 0);
        if (d < 0.08) continue;
        const hk = `${Math.round(p[0] * 20)},${Math.round(p[1] * 20)}`;
        if (seenHoles.has(hk)) continue;
        seenHoles.add(hk);
        const [hx, hy] = mapXY(p[0], p[1]);
        const r = d * 0.5;
        for (let s = 0; s < B_SEGS; s++) {
          const a0 = (s / B_SEGS) * Math.PI * 2;
          const a1 = ((s + 1) / B_SEGS) * Math.PI * 2;
          const c0 = Math.cos(a0), s0 = Math.sin(a0);
          const c1 = Math.cos(a1), s1 = Math.sin(a1);
          const x0 = hx + c0 * r, y0 = hy + s0 * r;
          const x1 = hx + c1 * r, y1 = hy + s1 * r;
          barrelPos.push(
            x0, y0, zBot,  x1, y1, zBot,  x1, y1, zTop,
            x0, y0, zBot,  x1, y1, zTop,  x0, y0, zTop
          );
          barrelNorm.push(
            -c0, -s0, 0,  -c1, -s1, 0,  -c1, -s1, 0,
            -c0, -s0, 0,  -c1, -s1, 0,  -c0, -s0, 0
          );
        }
        barrelCount++;
      }
    }
    let barrelMesh = null;
    if (barrelPos.length >= 9) {
      const posBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(barrelPos), gl.STATIC_DRAW);
      const normBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(barrelNorm), gl.STATIC_DRAW);
      barrelMesh = { posBuf, normBuf, count: barrelPos.length / 3, color: [0.82, 0.67, 0.38, 1.0] };
    }

    const pMin = mapXY(xmin, ymin);
    const pMax = mapXY(xmax, ymax);
    const minX = Math.min(pMin[0], pMax[0]), maxX = Math.max(pMin[0], pMax[0]);
    const minY = Math.min(pMin[1], pMax[1]), maxY = Math.max(pMin[1], pMax[1]);
    const sceneBbox = {
      min: [minX, minY, zBot],
      max: [maxX, maxY, zTop],
      center: [(minX + maxX) * 0.5, (minY + maxY) * 0.5, (zBot + zTop) * 0.5],
      size: [Math.max(1e-3, maxX - minX), Math.max(1e-3, maxY - minY), thick],
    };

    v3d.pcbScene = {
      bbox: sceneBbox,
      align,
      zBot,
      zTop,
      thick,
      boardBbox: bbox,
      texW,
      texH,
      maskCanvases,
      scratch1,
      scratch2,
      compositeCanvas,
      topTex: null,
      botTex: null,
      topVbo,
      botVbo,
      innerSheets,
      edgeMesh,
      barrelMesh,
      barrelCount,
      hasModelBoardMesh: hasModel && Boolean(v3d.model.meshes.find(m => m.isBoard)),
      buildPending: true,
    };

    updatePcb3dMeshColors(v3d.pcbScene);

    // Spread visible layer rasterization and WebGL texture uploads across animation frames
    const targetScene = v3d.pcbScene;
    const targetGl = gl;
    const buildGen = ++v3d.pcbBuildGen;
    const tasks = [];
    for (const lyr of layers) {
      const role = get3dLayerRole(lyr);
      if (role !== 'other' && role !== 'inner-copper' && is3dLayerVis(lyr.name)) {
        tasks.push({ kind: 'mask', lyr });
      }
    }
    tasks.push({ kind: 'upload-top' });
    tasks.push({ kind: 'upload-bot' });
    for (const sh of innerSheets) {
      if (is3dLayerVis(sh.name)) {
        tasks.push({ kind: 'mask', lyr: sh.lyr });
        tasks.push({ kind: 'upload-inner', sh });
      }
    }

    let taskIdx = 0;
    const FRAME_BUDGET_MS = 12;
    const stepBuild = () => {
      v3d.pcbBuildRaf = 0;
      if (
        buildGen !== v3d.pcbBuildGen ||
        v3d.pcbScene !== targetScene ||
        v3d.contextLost ||
        v3d.gl !== targetGl ||
        (targetGl.isContextLost && targetGl.isContextLost())
      ) {
        return;
      }
      const frameStart = performance.now();
      let uploaded = false;
      while (taskIdx < tasks.length) {
        const t = tasks[taskIdx++];
        if (t.kind === 'mask') {
          if (is3dLayerVis(t.lyr.name) && !targetScene.maskCanvases.has(t.lyr.name)) {
            targetScene.maskCanvases.set(t.lyr.name, rasterizePcb3dLayerMask(t.lyr, texW, texH, bbox));
          }
        } else if (t.kind === 'upload-top') {
          const topCol = composePcb3dSideCanvas('top', targetScene);
          targetScene.topTex = v3dUploadCanvasTex(targetGl, targetScene.topTex, topCol, true, Boolean(targetScene.topTex));
          uploaded = true;
        } else if (t.kind === 'upload-bot') {
          const botCol = composePcb3dSideCanvas('bottom', targetScene);
          targetScene.botTex = v3dUploadCanvasTex(targetGl, targetScene.botTex, botCol, true, Boolean(targetScene.botTex));
          uploaded = true;
        } else if (t.kind === 'upload-inner') {
          if (is3dLayerVis(t.sh.name)) {
            ensurePcb3dLayerMask(t.sh.lyr, targetScene);
            const ic = composePcb3dInnerCanvas(t.sh.lyr, targetScene);
            t.sh.tex = v3dUploadCanvasTex(targetGl, t.sh.tex, ic, true, Boolean(t.sh.tex));
            uploaded = true;
          }
        }
        if (performance.now() - frameStart >= FRAME_BUDGET_MS) break;
      }
      if (uploaded) request3dRender();
      if (taskIdx < tasks.length) {
        v3d.pcbBuildRaf = requestAnimationFrame(stepBuild);
      } else {
        targetScene.buildPending = false;
        request3dRender();
      }
    };
    v3d.pcbBuildRaf = requestAnimationFrame(stepBuild);
    return v3d.pcbScene;
  }

  function build3dMeshBatches(meshes, canUint32) {
    const partitions = new Map();
    for (let i = 0; i < meshes.length; i++) {
      const m = meshes[i];
      if (!m || !m.positions || !m.normals) continue;
      const vCount = Math.floor(m.positions.length / 3);
      if (vCount < 3) continue;
      const hasIdx = Boolean(m.indices && m.indices.length >= 3);
      const triCount = hasIdx ? Math.floor(m.indices.length / 3) : Math.floor(vCount / 3);
      if (triCount <= 0) continue;

      const rawColor = m.color || [0.68, 0.72, 0.78, 1];
      const alpha = rawColor.length >= 4 && Number.isFinite(rawColor[3]) ? rawColor[3] : 1;
      const isBoard = Boolean(m.isBoard);
      const key = (isBoard ? '1:' : '0:') + Math.round(alpha * 10000);
      let part = partitions.get(key);
      if (!part) {
        part = { isBoard, alpha, items: [] };
        partitions.set(key, part);
      }
      part.items.push({
        mesh: m,
        refdes: m.refdes ? String(m.refdes) : '',
        r: Number(rawColor[0]) || 0,
        g: Number(rawColor[1]) || 0,
        b: Number(rawColor[2]) || 0,
        vCount,
        hasIdx,
        iCount: triCount * 3,
      });
    }

    const batches = [];
    const refRanges = Object.create(null);
    const maxChunkVerts = canUint32 ? Infinity : 65535;
    const maxUnsharedTris = 21845; // 21845 * 3 = 65535 vertices

    const recordRefRange = (refdes, batchIdx, indexOffset, indexCount) => {
      if (!refdes || indexCount <= 0) return;
      let list = refRanges[refdes];
      if (!list) {
        refRanges[refdes] = [{ batchIdx, indexOffset, indexCount }];
        return;
      }
      const prev = list[list.length - 1];
      if (prev.batchIdx === batchIdx && prev.indexOffset + prev.indexCount === indexOffset) {
        prev.indexCount += indexCount;
      } else {
        list.push({ batchIdx, indexOffset, indexCount });
      }
    };

    const flushChunk = (items, totalVerts, totalIndices, isBoard, alpha) => {
      if (!items.length || totalVerts <= 0 || totalIndices <= 0) return;
      const batchIdx = batches.length;
      const positions = new Float32Array(totalVerts * 3);
      const normals = new Float32Array(totalVerts * 3);
      const colors = new Float32Array(totalVerts * 3);
      const isUint32 = totalVerts > 65535;
      const indices = isUint32 ? new Uint32Array(totalIndices) : new Uint16Array(totalIndices);

      let vertBase = 0;
      let idxOff = 0;
      for (let ii = 0; ii < items.length; ii++) {
        const it = items[ii];
        const m = it.mesh;
        const vCount = it.vCount;
        const floatLen = vCount * 3;
        const dstOff = vertBase * 3;
        positions.set(m.positions.subarray(0, floatLen), dstOff);
        normals.set(m.normals.subarray(0, floatLen), dstOff);

        const cr = it.r, cg = it.g, cb = it.b;
        const mCols = m.colors;
        if (mCols && mCols.length >= floatLen) {
          for (let k = 0; k < floatLen; k += 3) {
            colors[dstOff + k]     = mCols[k]     * cr;
            colors[dstOff + k + 1] = mCols[k + 1] * cg;
            colors[dstOff + k + 2] = mCols[k + 2] * cb;
          }
        } else {
          for (let k = 0; k < floatLen; k += 3) {
            colors[dstOff + k]     = cr;
            colors[dstOff + k + 1] = cg;
            colors[dstOff + k + 2] = cb;
          }
        }

        const iCount = it.iCount;
        if (it.hasIdx) {
          const srcIdx = m.indices;
          for (let k = 0; k < iCount; k++) {
            indices[idxOff + k] = srcIdx[k] + vertBase;
          }
        } else {
          for (let k = 0; k < iCount; k++) {
            indices[idxOff + k] = vertBase + k;
          }
        }

        if (it.refdes) {
          recordRefRange(it.refdes, batchIdx, idxOff, iCount);
        }
        vertBase += vCount;
        idxOff += iCount;
      }

      batches.push({
        isBoard,
        alpha,
        positions,
        normals,
        colors,
        indices,
        isUint32,
        count: totalIndices,
      });
    };

    const flushOversizedMesh16 = (it, isBoard, alpha) => {
      const m = it.mesh;
      const totalTris = it.iCount / 3;
      const srcPos = m.positions;
      const srcNorm = m.normals;
      const srcCol = m.colors && m.colors.length >= it.vCount * 3 ? m.colors : null;
      const srcIdx = it.hasIdx ? m.indices : null;
      const cr = it.r, cg = it.g, cb = it.b;

      for (let tStart = 0; tStart < totalTris; tStart += maxUnsharedTris) {
        const tCount = Math.min(maxUnsharedTris, totalTris - tStart);
        const iCount = tCount * 3;
        const batchIdx = batches.length;
        const positions = new Float32Array(iCount * 3);
        const normals = new Float32Array(iCount * 3);
        const colors = new Float32Array(iCount * 3);
        const indices = new Uint16Array(iCount);

        for (let k = 0; k < iCount; k++) {
          const srcVert = srcIdx ? srcIdx[tStart * 3 + k] : (tStart * 3 + k);
          const sv = srcVert * 3;
          const dv = k * 3;
          positions[dv] = srcPos[sv];
          positions[dv + 1] = srcPos[sv + 1];
          positions[dv + 2] = srcPos[sv + 2];
          normals[dv] = srcNorm[sv];
          normals[dv + 1] = srcNorm[sv + 1];
          normals[dv + 2] = srcNorm[sv + 2];
          if (srcCol) {
            colors[dv] = srcCol[sv] * cr;
            colors[dv + 1] = srcCol[sv + 1] * cg;
            colors[dv + 2] = srcCol[sv + 2] * cb;
          } else {
            colors[dv] = cr;
            colors[dv + 1] = cg;
            colors[dv + 2] = cb;
          }
          indices[k] = k;
        }

        if (it.refdes) {
          recordRefRange(it.refdes, batchIdx, 0, iCount);
        }
        batches.push({
          isBoard,
          alpha,
          positions,
          normals,
          colors,
          indices,
          isUint32: false,
          count: iCount,
        });
      }
    };

    for (const part of partitions.values()) {
      part.items.sort((a, b) => (a.refdes < b.refdes ? -1 : (a.refdes > b.refdes ? 1 : 0)));
      let chunkItems = [];
      let chunkVerts = 0;
      let chunkIndices = 0;

      for (let i = 0; i < part.items.length; i++) {
        const it = part.items[i];
        if (!canUint32 && it.vCount > maxChunkVerts) {
          flushChunk(chunkItems, chunkVerts, chunkIndices, part.isBoard, part.alpha);
          chunkItems = [];
          chunkVerts = 0;
          chunkIndices = 0;
          flushOversizedMesh16(it, part.isBoard, part.alpha);
          continue;
        }
        if (chunkItems.length > 0 && chunkVerts + it.vCount > maxChunkVerts) {
          flushChunk(chunkItems, chunkVerts, chunkIndices, part.isBoard, part.alpha);
          chunkItems = [];
          chunkVerts = 0;
          chunkIndices = 0;
        }
        chunkItems.push(it);
        chunkVerts += it.vCount;
        chunkIndices += it.iCount;
      }
      flushChunk(chunkItems, chunkVerts, chunkIndices, part.isBoard, part.alpha);
    }

    return { batches, refRanges };
  }

  function compute3dComplementRanges(totalCount, excludedIntervals) {
    if (totalCount <= 0) return [];
    if (!excludedIntervals || !excludedIntervals.length) return [[0, totalCount]];
    const sorted = excludedIntervals.slice().sort((a, b) => a[0] - b[0]);
    const out = [];
    let cursor = 0;
    for (let i = 0; i < sorted.length; i++) {
      const s = sorted[i][0];
      const e = sorted[i][1];
      if (s > cursor) out.push([cursor, Math.min(s, totalCount) - cursor]);
      if (e > cursor) cursor = e;
      if (cursor >= totalCount) break;
    }
    if (cursor < totalCount) out.push([cursor, totalCount - cursor]);
    return out;
  }

  function upload3dModel(model) {
    dispose3dGpuMeshes();
    v3d.safeTexCap = 0;
    v3d.model = (model && Array.isArray(model.meshes) && model.meshes.length) ? model : null;
    v3d.showModel3d = true;
    if (view3dShowModelWrap) view3dShowModelWrap.hidden = !v3d.model;
    if (view3dShowModelChk) view3dShowModelChk.checked = true;
    v3d.compMap = Object.create(null);
    v3d.selectedRefs.clear();
    v3d.hoverRef = '';
    v3d.hoverPcbHit = null;
    v3d.copperSummary = null;

    const caps = getDataCapabilities(CP_DATA);
    const hasPcb = caps.hasPcb;
    if (hasPcb) {
      init3dPcbLayerDefaults();
    } else {
      v3d.pcbLayerColors = Object.create(null);
      v3d.pcbLayerVis = Object.create(null);
      v3d.pcbActiveLayer = '';
      v3d.pcbColorsCustomized = false;
    }

    if (!v3d.model && !hasPcb) {
      v3d.pendingInit = false;
      if (view3dEmpty) {
        view3dEmpty.hidden = false;
        view3dEmpty.innerHTML = 'No PCB or 3D model loaded · Open <strong>Add new files</strong> to load PCB fabrication files or a 3D model (<code>.glb</code>, <code>.step</code>, <code>.stpz</code>, <code>.u3d</code>, <code>3D .pdf</code>, <code>.wrl</code>, <code>.ply</code>, <code>.stl</code>, <code>.brep</code>, <code>.xao</code>, <code>.emn</code>)';
        if (is3dViewMounted()) {
          announceStatus(view3dEmpty.textContent, { politeness: 'polite', dedupeKey: 'cp-3d-empty', skipIfSame: true });
        }
      }
      render3dPcbLayersPanel();
      render3dProperties();
      render3dComponentList();
      render3dNetsList();
      update3dFooter();
      request3dRender();
      return;
    }

    if (view3dEmpty) view3dEmpty.hidden = true;
    // Defer WebGL context acquisition & GPU uploads until the 3D pane is actually mounted and visible
    if (!is3dViewMounted()) {
      v3d.pendingInit = true;
      v3d.selectionUiDirty = true;
      v3d.compListDirty = true;
      v3d.netsListDirty = true;
      arCompListDirty = true;
      set3dAppTab(hasPcb ? 'layers' : 'props');
      update3dFooter();
      return;
    }
    v3d.pendingInit = false;

    if (!init3dWebGL()) {
      if (view3dEmpty) {
        view3dEmpty.hidden = false;
        view3dEmpty.textContent = 'WebGL is unavailable in this browser context.';
        announceStatus(view3dEmpty.textContent, { politeness: 'polite', dedupeKey: 'cp-3d-empty', skipIfSame: true });
      }
      return;
    }

    if (v3d.model) {
      for (const c of v3d.model.components || []) {
        v3d.compMap[c.refdes] = c;
      }
      const gl = v3d.gl;
      const canUint32 = v3d.isWebGL2 || !!v3d.uintExt;
      const { batches, refRanges } = build3dMeshBatches(v3d.model.meshes, canUint32);
      v3d.refRanges = refRanges;

      for (let bi = 0; bi < batches.length; bi++) {
        const b = batches[bi];
        const posBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.bufferData(gl.ARRAY_BUFFER, b.positions, gl.STATIC_DRAW);

        const normBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
        gl.bufferData(gl.ARRAY_BUFFER, b.normals, gl.STATIC_DRAW);

        const colBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
        gl.bufferData(gl.ARRAY_BUFFER, b.colors, gl.STATIC_DRAW);

        const idxBuf = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, b.indices, gl.STATIC_DRAW);

        v3d.gpuBatches.push({
          isBoard: b.isBoard,
          alpha: b.alpha,
          posBuf,
          normBuf,
          colBuf,
          idxBuf,
          idxType: b.isUint32 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT,
          idxBytes: b.isUint32 ? 4 : 2,
          count: b.count,
        });
      }

      // Release duplicate CPU typed arrays after GPU upload (metadata & bbox remain)
      for (let i = 0; i < v3d.model.meshes.length; i++) {
        const m = v3d.model.meshes[i];
        if (!m) continue;
        m.positions = null;
        m.normals = null;
        m.colors = null;
        m.indices = null;
      }
    }

    if (hasPcb) {
      buildPcb3dScene();
    }

    const sb = get3dSceneBbox();
    if (sb) {
      const sz = sb.size;
      v3d.radius = Math.max(1, Math.hypot(sz[0], sz[1], sz[2]) * 0.5);
      v3d.baseDist = v3d.radius * 2.35;
      fit3dCamera(true);
    }
    arCompListDirty = true;
    render3dPcbLayersPanel();
    render3dProperties();
    renderPcbComponentList();
    render3dComponentList();
    render3dNetsList();
    set3dAppTab(hasPcb ? 'layers' : 'props');
    update3dFooter();
    resize3dCanvas();
    if (state.selection.length || v3d.selectionUiDirty) sync3dSelection(false);
  }

  function resize3dCanvas() {
    if (!view3dVp || !view3dCanvas) return;
    const rect = refresh3dVpRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    if (v3d.pendingInit && is3dViewMounted()) {
      v3d.pendingInit = false;
      upload3dModel(CP_DATA?.model3d || null);
      return;
    }
    if (v3d.selectionUiDirty && is3dViewMounted()) {
      sync3dSelection(false);
    }
    if (is3dViewMounted() && view3dEmpty && !view3dEmpty.hidden && view3dEmpty.textContent) {
      announceStatus(view3dEmpty.textContent, { politeness: 'polite', dedupeKey: 'cp-3d-empty', skipIfSame: true });
    }
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const nw = Math.round(rect.width * dpr);
    const nh = Math.round(rect.height * dpr);
    if (view3dCanvas.width !== nw || view3dCanvas.height !== nh) {
      view3dCanvas.width = nw;
      view3dCanvas.height = nh;
      request3dRender();
    }
  }

  function update3dModeButtons() {
    if (view3dSeg) {
      const topBtn = view3dSeg.querySelector('[data-3d-view="top"]');
      const botBtn = view3dSeg.querySelector('[data-3d-view="bottom"]');
      if (topBtn) topBtn.classList.toggle('active', v3d.viewPreset === 'top');
      if (botBtn) botBtn.classList.toggle('active', v3d.viewPreset === 'bottom');
    }
    if (view3dVcIso) {
      view3dVcIso.classList.toggle('active', v3d.isoActive);
      view3dVcIso.setAttribute('aria-pressed', v3d.isoActive ? 'true' : 'false');
      const projHint = window.__XPROBE_SHORTCUTS__ ? window.__XPROBE_SHORTCUTS__.formatHint('I') : ' (I)';
      view3dVcIso.title = v3d.isoActive
        ? `Isometric render active${projHint} — click for Perspective`
        : `Perspective render active${projHint} — click for Isometric`;
    }
    if (view3dOrbitBtn) {
      const isOrbit = v3d.spatialTool === 'orbit';
      view3dOrbitBtn.classList.toggle('active', isOrbit);
      view3dOrbitBtn.setAttribute('aria-pressed', isOrbit ? 'true' : 'false');
    }
    if (view3dPanBtn) {
      const isPan = v3d.spatialTool === 'pan';
      view3dPanBtn.classList.toggle('active', isPan);
      view3dPanBtn.setAttribute('aria-pressed', isPan ? 'true' : 'false');
    }
    if (view3dXrayBtn) {
      view3dXrayBtn.classList.toggle('active', v3d.xrayActive);
      view3dXrayBtn.setAttribute('aria-pressed', v3d.xrayActive ? 'true' : 'false');
    }
    if (view3dXrayChk) {
      view3dXrayChk.checked = !!v3d.xrayActive;
    }
    update3dFooter();
  }

  function update3dFooter() {
    if (!view3dFooter) return;
    const m = v3d.model;
    const sc = v3d.pcbScene;
    const toolLbl = v3d.spatialTool === 'pan' ? 'Pan' : 'Orbit';
    const projLbl = v3d.isoActive ? 'Isometric' : 'Perspective';
    const viewLbl = V3D_VIEW_LABELS[v3d.viewPreset] || 'Free';
    const xrayLbl = v3d.xrayActive ? ' · X-Ray' : '';
    let leftTxt = '3D View: —';
    if (m && sc) {
      leftTxt = `${m.format} + PCB · ${m.stats.triangles.toLocaleString()} tris · ${m.bbox.size[0].toFixed(1)}×${m.bbox.size[1].toFixed(1)}×${m.bbox.size[2].toFixed(1)} mm`;
    } else if (m) {
      leftTxt = `${m.format} · ${m.stats.triangles.toLocaleString()} tris · ${m.bbox.size[0].toFixed(1)}×${m.bbox.size[1].toFixed(1)}×${m.bbox.size[2].toFixed(1)} mm`;
    } else if (sc) {
      const cuCnt = (CP_DATA?.pcb?.layers || []).filter(l => l.group === 'copper').length;
      leftTxt = `Bare PCB 3D · ${cuCnt} Cu · ${sc.bbox.size[0].toFixed(1)}×${sc.bbox.size[1].toFixed(1)}×${sc.bbox.size[2].toFixed(1)} mm`;
    }
    const rightTxt = `${toolLbl} · ${viewLbl} · ${projLbl}${xrayLbl}`;
    view3dFooter.innerHTML = `<span>${escHtml(leftTxt)}</span><span>${escHtml(rightTxt)}</span>`;
  }

  function compute3dFitDist(preset = 'iso') {
    const sb = get3dSceneBbox();
    if (!sb) return v3d.baseDist;
    const sz = sb.size;
    const fovHalf = Math.tan(18 * Math.PI / 180);
    const rect = view3dVp ? getCached3dRect() : null;
    const aspect = rect && rect.width > 0 && rect.height > 0 ? rect.width / rect.height : 1.3;
    if (preset === 'top' || preset === 'bottom') {
      const halfH = Math.max(sz[1] * 0.5, (sz[0] * 0.5) / Math.max(aspect, 0.25)) * 1.16;
      return Math.max(1, halfH / fovHalf);
    }
    if (preset === 'front' || preset === 'back') {
      const halfH = Math.max(sz[2] * 0.5, (sz[0] * 0.5) / Math.max(aspect, 0.25)) * 1.18;
      return Math.max(1, halfH / fovHalf);
    }
    if (preset === 'left' || preset === 'right') {
      const halfH = Math.max(sz[2] * 0.5, (sz[1] * 0.5) / Math.max(aspect, 0.25)) * 1.18;
      return Math.max(1, halfH / fovHalf);
    }
    const halfSpan = Math.max(v3d.radius, v3d.radius / Math.max(aspect, 0.35)) * 1.12;
    return Math.max(1, halfSpan / fovHalf);
  }

  function fit3dCamera(immediate = false) {
    const sb = get3dSceneBbox();
    if (!sb) return;
    const c = sb.center;
    v3d.tgt.tx = c[0];
    v3d.tgt.ty = c[1];
    v3d.tgt.tz = c[2];
    v3d.tgt.dist = compute3dFitDist(v3d.viewPreset);
    if (immediate) {
      v3d.tgt.q = Q_TOP.slice();
      v3d.viewPreset = 'top';
      v3d.tgt.dist = compute3dFitDist('top');
      v3d.tgt.ortho = v3d.isoActive ? 1 : 0;
      v3d.tgt.xray = v3d.xrayActive ? 1 : 0;
      v3d.cur.q = v3d.tgt.q.slice();
      v3d.cur.dist = v3d.tgt.dist;
      v3d.cur.tx = v3d.tgt.tx;
      v3d.cur.ty = v3d.tgt.ty;
      v3d.cur.tz = v3d.tgt.tz;
      v3d.cur.ortho = v3d.tgt.ortho;
      v3d.cur.xray = v3d.tgt.xray;
    }
    update3dModeButtons();
    request3dRender();
  }

  function toggle3dIsoMode() {
    v3d.isoActive = !v3d.isoActive;
    v3d.tgt.ortho = v3d.isoActive ? 1 : 0;
    update3dModeButtons();
    request3dRender();
  }

  function set3dViewPreset(preset, shouldFit = false) {
    if (preset === 'iso') {
      toggle3dIsoMode();
      return;
    }
    const sb = get3dSceneBbox();
    if (!sb) return;
    const c = sb.center;
    if (V3D_VIEWCUBE_TARGETS[preset]) {
      v3d.viewPreset = preset;
      v3d.tgt.q = V3D_VIEWCUBE_TARGETS[preset].q.slice();
      if (shouldFit) {
        v3d.tgt.tx = c[0];
        v3d.tgt.ty = c[1];
        v3d.tgt.tz = c[2];
        v3d.tgt.dist = compute3dFitDist(preset);
      }
    }
    update3dModeButtons();
    request3dRender();
  }

  function set3dViewCubeTarget(id) {
    const target = V3D_VIEWCUBE_TARGETS[id];
    if (!target) return;
    v3d.viewPreset = id;
    v3d.tgt.q = target.q.slice();
    update3dModeButtons();
    request3dRender();
  }

  function focus3dComponent(refdes) {
    if (!has3dScene() || !refdes) return;
    const comp = v3d.compMap[refdes];
    if (comp) {
      const b = comp.bbox;
      v3d.tgt.tx = comp.center[0];
      v3d.tgt.ty = comp.center[1];
      v3d.tgt.tz = comp.center[2];
      const span = Math.max(2.5, Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]));
      v3d.tgt.dist = Math.max(v3d.radius * 0.22, Math.min(v3d.baseDist * 0.85, span * 3.8));
      const backDir = qRotVec(v3d.tgt.q, [0, 0, 1]);
      if (comp.side === 'bottom' && backDir[2] > 0.25) {
        v3d.tgt.q = qNorm(qMul(qFromAxisAngle(0, 0, 1, -0.55), qFromAxisAngle(1, 0, 0, Math.PI - 0.85)));
        v3d.viewPreset = 'free';
        update3dModeButtons();
      } else if (comp.side === 'top' && backDir[2] < -0.25) {
        v3d.tgt.q = Q_ISO.slice();
        v3d.viewPreset = 'free';
        update3dModeButtons();
      }
      request3dRender();
      return;
    }
    // Bare PCB fallback: focus on component footprint location on board surface
    const sc = v3d.pcbScene;
    const pc = compByRef ? ownGet(compByRef, refdes) : null;
    if (!sc || !pc) return;
    const align = sc.align;
    const wx = pc.x + align.offX;
    const wy = pc.y * align.yFlip + align.offY;
    const isBot = String(pc.side || '').toLowerCase().startsWith('b');
    const wz = isBot ? sc.zBot : sc.zTop;
    v3d.tgt.tx = wx;
    v3d.tgt.ty = wy;
    v3d.tgt.tz = wz;
    const bb = pc.bbox;
    const span = bb ? Math.max(3.0, Math.hypot(bb[2] - bb[0], bb[3] - bb[1])) : 6.0;
    v3d.tgt.dist = Math.max(v3d.radius * 0.22, Math.min(v3d.baseDist * 0.85, span * 4.0));
    const backDir = qRotVec(v3d.tgt.q, [0, 0, 1]);
    if (isBot && backDir[2] > 0.25) {
      v3d.tgt.q = Q_BOT.slice();
      v3d.viewPreset = 'bottom';
      update3dModeButtons();
    } else if (!isBot && backDir[2] < -0.25) {
      v3d.tgt.q = Q_TOP.slice();
      v3d.viewPreset = 'top';
      update3dModeButtons();
    }
    request3dRender();
  }

  function build3dCopperOverlay() {
    dispose3dCopperBatches(true);
    v3d.copperSummary = null;
    v3d.copperOverlayDirty = false;
    if (!has3dScene() || !CP_DATA?.pcb?.layers?.length || !state.selection.length) return null;

    const ovStart = performance.now();
    const OV_BUDGET_MS = 220;
    const MAX_SEL_VIAS = 2000;
    const MAX_PAD_RINGS = 2000;

    // Gather selected net indices + pin locations + component footprints (for bare PCB) + hitKind
    const netIdxSet = new Set();
    const netNames = [];
    const pinTargets = [];
    const compTargets = [];
    let primaryHitKind = '';
    for (const s of state.selection) {
      if (s.hitKind && !primaryHitKind) primaryHitKind = s.hitKind;
      if (s.type === 'net' && s.id) {
        const idx = ownGet(netNameToIdx, s.id);
        if (idx !== undefined && !netIdxSet.has(idx)) {
          netIdxSet.add(idx);
          netNames.push(s.id);
        }
      } else if (s.type === 'pin') {
        if (s.net) {
          const idx = ownGet(netNameToIdx, s.net);
          if (idx !== undefined && !netIdxSet.has(idx)) {
            netIdxSet.add(idx);
            netNames.push(s.net);
          }
        }
        const pc = compByRef ? ownGet(compByRef, s.ref) : null;
        const pp = pc?.pins?.find(p => String(p.pin) === String(s.pin));
        if (pp) pinTargets.push({ x: pp.x, y: pp.y, side: pc.side || 'top' });
      } else if (s.type === 'comp' && s.id && !v3d.compMap[s.id]) {
        const pc = compByRef ? ownGet(compByRef, s.id) : null;
        if (pc) compTargets.push(pc);
      }
    }
    if (!netIdxSet.size && !pinTargets.length && !compTargets.length) return null;

    const sc = v3d.pcbScene;
    const gl = v3d.gl;
    const boardMesh = v3d.model?.meshes?.find(m => m.isBoard);
    const zBot = sc ? sc.zBot : (boardMesh ? boardMesh.bbox[2] : (v3d.model.bbox.center[2] - 0.8));
    const zTop = sc ? sc.zTop : (boardMesh ? boardMesh.bbox[5] : (v3d.model.bbox.center[2] + 0.8));
    const align = sc ? sc.align : (v3d.model?.pcbAlignment || { offX: 0, offY: 0, yFlip: 1 });
    const bbox = sc ? sc.boardBbox : (CP_DATA.pcb.bbox || [0, 0, 100, 100]);
    const [xmin, ymin, xmax, ymax] = bbox;
    const bw = Math.max(1e-3, xmax - xmin);
    const bh = Math.max(1e-3, ymax - ymin);
    const glMaxTex = gl ? (gl.getParameter(gl.MAX_TEXTURE_SIZE) || 1024) : 1024;
    const safeOvCap = v3d.safeTexCap > 0 ? Math.min(1024, v3d.safeTexCap) : 1024;
    const maxOvDim = Math.min(safeOvCap, glMaxTex);
    let texW, texH;
    if (bw >= bh) {
      texW = maxOvDim;
      texH = Math.max(64, Math.min(maxOvDim, Math.round(maxOvDim * (bh / bw))));
    } else {
      texH = maxOvDim;
      texW = Math.max(64, Math.min(maxOvDim, Math.round(maxOvDim * (bw / bh))));
    }
    const sx = texW / bw;
    const sy = texH / bh;
    const scale = Math.min(sx, sy);
    const minHiLine = 1.8 / scale;
    const mapXY = (x, y) => [x + align.offX, y * align.yFlip + align.offY];

    // Assign Z height per copper layer
    const copperLayers = CP_DATA.pcb.layers.filter(l => l.group === 'copper');
    const layerZ = new Map();
    const nCu = copperLayers.length;
    const capOff = sc?.hasModelBoardMesh ? 0.055 : 0.035;
    copperLayers.forEach((l, i) => {
      const role = get3dLayerRole(l);
      if (role === 'top-copper') layerZ.set(l.name, zTop + capOff);
      else if (role === 'bot-copper') layerZ.set(l.name, zBot - capOff);
      else {
        const frac = nCu > 2 ? (i / (nCu - 1)) : 0.5;
        layerZ.set(l.name, zTop - frac * (zTop - zBot));
      }
    });

    let trackCnt = 0, viaCnt = 0, padCnt = 0, zoneCnt = 0;
    const touchedLayers = new Set();
    let sumX = 0, sumY = 0, sumZ = 0, sumN = 0;
    const addPt = (x, y, z) => { sumX += x; sumY += y; sumZ += z; sumN++; };

    const viaBarrelPos = [];
    const viaBarrelNorm = [];
    const seenViaPos = new Set();
    const pushViaCylinder = (wx, wy, r) => {
      if (seenViaPos.size >= MAX_SEL_VIAS) return;
      const key = `${Math.round(wx * 20)},${Math.round(wy * 20)}`;
      if (seenViaPos.has(key)) return;
      seenViaPos.add(key);
      const segs = 10;
      const zb = zBot - capOff - 0.03;
      const zt = zTop + capOff + 0.03;
      for (let s = 0; s < segs; s++) {
        const a0 = (s / segs) * Math.PI * 2;
        const a1 = ((s + 1) / segs) * Math.PI * 2;
        const c0 = Math.cos(a0), s0 = Math.sin(a0);
        const c1 = Math.cos(a1), s1 = Math.sin(a1);
        const x0 = wx + c0 * r, y0 = wy + s0 * r;
        const x1 = wx + c1 * r, y1 = wy + s1 * r;
        viaBarrelPos.push(
          x0, y0, zb,  x1, y1, zb,  x1, y1, zt,
          x0, y0, zb,  x1, y1, zt,  x0, y0, zt
        );
        viaBarrelNorm.push(
          c0, s0, 0,  c1, s1, 0,  c1, s1, 0,
          c0, s0, 0,  c1, s1, 0,  c0, s0, 0
        );
      }
    };

    // Pool per-Z overlay canvases and GPU textures across selection clicks (lazily activated per layer)
    const overlayBuckets = new Map();
    const getBucket = (zKey, z, nz, isInner) => {
      let b = overlayBuckets.get(zKey);
      if (!b) {
        let entry = v3d.copperOverlayPool.get(zKey);
        if (!entry) {
          const canvas = document.createElement('canvas');
          canvas.width = texW;
          canvas.height = texH;
          const ctx = canvas.getContext('2d');
          entry = { canvas, ctx, tex: null, texW: 0, texH: 0, vbo: null, vboKey: '', gl: null };
          v3d.copperOverlayPool.set(zKey, entry);
        } else {
          if (entry.canvas.width !== texW || entry.canvas.height !== texH) {
            entry.canvas.width = texW;
            entry.canvas.height = texH;
          }
          entry.ctx.setTransform(1, 0, 0, 1, 0, 0);
          entry.ctx.globalCompositeOperation = 'source-over';
          entry.ctx.globalAlpha = 1;
          entry.ctx.clearRect(0, 0, texW, texH);
        }
        entry.ctx.setTransform(sx, 0, 0, -sy, -xmin * sx, ymax * sy);
        b = { zKey, z, nz, isInner, entry, canvas: entry.canvas, ctx: entry.ctx, dirty: false };
        overlayBuckets.set(zKey, b);
      }
      return b;
    };

    // Draw selected PCB features matching 2D PCB view (batched, zero shadowBlur, time-budgeted)
    for (const lyr of CP_DATA.pcb.layers) {
      if (performance.now() - ovStart > OV_BUDGET_MS) break;
      const isDrill = lyr.group === 'drill';
      const isCu = lyr.group === 'copper';
      if (!isCu && !isDrill) continue;

      const role = get3dLayerRole(lyr);
      const isTop = role === 'top-copper';
      const isBot = role === 'bot-copper';
      const isInner = role === 'inner-copper';
      const baseColor = isDrill ? '#38BDF8' : (lyr.color || get3dLayerColor(lyr.name, '#FACC15'));
      const hiColor = brightenHex(baseColor, 1.38);
      const hiPolyColor = hexToRgba(baseColor, 0.68);
      const z = isDrill ? (zTop + capOff) : (layerZ.has(lyr.name) ? layerZ.get(lyr.name) : (zTop + capOff));

      let _targetBuckets = null;
      const getTargetBuckets = () => {
        if (!_targetBuckets) {
          _targetBuckets = isDrill
            ? [getBucket('top', zTop + capOff, 1, false), getBucket('bot', zBot - capOff, -1, false)]
            : [getBucket(isTop ? 'top' : (isBot ? 'bot' : lyr.name), z, isBot ? -1 : 1, isInner)];
        }
        return _targetBuckets;
      };

      // 1. Zones (filled copper pours with voids, matching 2D PCB view)
      if (isCu && lyr.polys && netIdxSet.size) {
        const matchedPolys = [];
        if (lyr._byNetPolys) {
          for (const nidx of netIdxSet) {
            const arr = lyr._byNetPolys.get(nidx);
            if (arr) for (const poly of arr) matchedPolys.push(poly);
          }
        } else {
          for (const poly of lyr.polys) if (netIdxSet.has(poly.n)) matchedPolys.push(poly);
        }
        if (matchedPolys.length) {
          const b = getTargetBuckets()[0];
          b.ctx.save();
          b.ctx.fillStyle = hiPolyColor;
          b.ctx.strokeStyle = hiColor;
          b.ctx.lineWidth = Math.max(0.12, 1.2 / scale);
          for (let pi = 0; pi < matchedPolys.length; pi++) {
            if ((pi & 15) === 0 && performance.now() - ovStart > OV_BUDGET_MS) break;
            const poly = matchedPolys[pi];
            fillWorldPoly(b.ctx, poly);
            const cList = poly.c ? poly.c.map(c => c.pts) : (poly.o ? [poly.o] : []);
            b.ctx.beginPath();
            for (const pts of cList) {
              if (!pts || pts.length < 3) continue;
              b.ctx.moveTo(pts[0][0], pts[0][1]);
              for (let k = 1; k < pts.length; k++) b.ctx.lineTo(pts[k][0], pts[k][1]);
              b.ctx.closePath();
            }
            b.ctx.stroke();
            zoneCnt++;
          }
          b.ctx.restore();
          b.dirty = true;
          touchedLayers.add(lyr.name);
        }
      }

      // 2. Tracks & Arcs (width-batched full-width paths, zero shadowBlur for instant heavy-net rendering)
      if (isCu && netIdxSet.size && performance.now() - ovStart <= OV_BUDGET_MS) {
        const matchedLines = [];
        if (lyr._byNetLines) {
          for (const nidx of netIdxSet) {
            const arr = lyr._byNetLines.get(nidx);
            if (arr) for (const seg of arr) matchedLines.push(seg);
          }
        } else if (lyr.lines) {
          for (const seg of lyr.lines) if (netIdxSet.has(seg[5])) matchedLines.push(seg);
        }

        const matchedArcs = [];
        if (lyr._byNetArcs && lyr.arcs && lyr._arcMeta) {
          for (const nidx of netIdxSet) {
            const idxs = lyr._byNetArcs.get(nidx);
            if (idxs) for (const ai of idxs) matchedArcs.push(ai);
          }
        }

        if (matchedLines.length || matchedArcs.length) {
          const b = getTargetBuckets()[0];
          const wBuckets = new Map();
          for (let si = 0; si < matchedLines.length; si++) {
            const seg = matchedLines[si];
            const lw = Math.max(seg[4] || 0.15, minHiLine);
            const qk = Math.round(lw * 20);
            let wb = wBuckets.get(qk);
            if (!wb) { wb = { w: lw, segs: [] }; wBuckets.set(qk, wb); }
            wb.segs.push(seg);
            trackCnt++;
            if (sumN < 4096) {
              const [x1, y1] = mapXY(seg[0], seg[1]);
              const [x2, y2] = mapXY(seg[2], seg[3]);
              addPt((x1 + x2) * 0.5, (y1 + y2) * 0.5, z);
            }
          }
          b.ctx.save();
          b.ctx.lineCap = 'round';
          b.ctx.lineJoin = 'round';
          for (const wb of wBuckets.values()) {
            if (performance.now() - ovStart > OV_BUDGET_MS) break;
            for (let k = 0; k < wb.segs.length; k += 512) {
              const end = Math.min(wb.segs.length, k + 512);
              b.ctx.beginPath();
              for (let j = k; j < end; j++) {
                const seg = wb.segs[j];
                b.ctx.moveTo(seg[0], seg[1]);
                b.ctx.lineTo(seg[2], seg[3]);
              }
              b.ctx.strokeStyle = hexToRgba(baseColor, 0.35);
              b.ctx.lineWidth = wb.w * 1.75;
              b.ctx.stroke();
              b.ctx.strokeStyle = hiColor;
              b.ctx.lineWidth = wb.w;
              b.ctx.stroke();
            }
          }
          if (matchedArcs.length && performance.now() - ovStart <= OV_BUDGET_MS) {
            b.ctx.strokeStyle = hiColor;
            for (let ai2 = 0; ai2 < matchedArcs.length; ai2++) {
              if ((ai2 & 127) === 0 && performance.now() - ovStart > OV_BUDGET_MS) break;
              const ai = matchedArcs[ai2];
              const arc = lyr.arcs[ai];
              const m = lyr._arcMeta[ai];
              if (!m) continue;
              b.ctx.lineWidth = Math.max(arc[7] || 0.15, minHiLine);
              b.ctx.beginPath();
              b.ctx.arc(arc[4], arc[5], m.r, m.sa, m.ea, m.acw);
              b.ctx.stroke();
              trackCnt++;
            }
          }
          b.ctx.restore();
          b.dirty = true;
          touchedLayers.add(lyr.name);
        }
      }

      // 3. Pads & Vias (exact filled shapes + crisp white rings + capped 3D glowing via barrels)
      if (lyr.pads && netIdxSet.size && performance.now() - ovStart <= OV_BUDGET_MS) {
        const matchedPads = [];
        if (lyr._byNetPads) {
          for (const nidx of netIdxSet) {
            const arr = lyr._byNetPads.get(nidx);
            if (arr) for (const p of arr) matchedPads.push(p);
          }
        } else {
          for (const p of lyr.pads) if (netIdxSet.has(p[6])) matchedPads.push(p);
        }
        if (matchedPads.length) {
          for (const b of getTargetBuckets()) {
            b.ctx.save();
            b.ctx.fillStyle = hiColor;
            drawWorldPadsRange(b.ctx, matchedPads, 0, matchedPads.length, scale, isDrill, isDrill, -1e9, -1e9, 1e9, 1e9, null);
            b.ctx.strokeStyle = '#FFFFFF';
            b.ctx.lineWidth = Math.max(0.08, 1.35 / scale);
            b.ctx.beginPath();
            const ringLimit = Math.min(matchedPads.length, MAX_PAD_RINGS);
            for (let ri = 0; ri < ringLimit; ri++) {
              const p = matchedPads[ri];
              const r = Math.max(p[3] || 0.25, p[4] || 0.25) * 0.55 + 1.2 / scale;
              b.ctx.moveTo(p[0] + r, p[1]);
              b.ctx.arc(p[0], p[1], r, 0, Math.PI * 2);
            }
            b.ctx.stroke();
            b.ctx.restore();
            b.dirty = true;
          }
          for (const p of matchedPads) {
            const [wx, wy] = mapXY(p[0], p[1]);
            const isVia = isDrill || Boolean(p[7]);
            if (isVia) {
              const r = Math.max(0.16, Math.max(p[3] || 0.3, p[4] || 0.3) * 0.5);
              pushViaCylinder(wx, wy, r);
              viaCnt++;
              if (sumN < 4096) addPt(wx, wy, (zTop + zBot) * 0.5);
            } else {
              padCnt++;
              if (sumN < 4096) addPt(wx, wy, z);
            }
          }
          touchedLayers.add(lyr.name);
        }
      }
    }

    // 4. Explicitly selected pin pad(s)
    for (const pt of pinTargets) {
      const isBot = String(pt.side).toLowerCase().startsWith('b');
      const b = getBucket(isBot ? 'bot' : 'top', isBot ? (zBot - capOff) : (zTop + capOff), isBot ? -1 : 1, false);
      b.ctx.save();
      b.ctx.fillStyle = '#34D399';
      b.ctx.strokeStyle = '#FFFFFF';
      b.ctx.lineWidth = Math.max(0.1, 1.6 / scale);
      b.ctx.beginPath();
      b.ctx.arc(pt.x, pt.y, 0.45, 0, Math.PI * 2);
      b.ctx.fill();
      b.ctx.stroke();
      b.ctx.restore();
      b.dirty = true;
      const [wx, wy] = mapXY(pt.x, pt.y);
      pushViaCylinder(wx, wy, 0.22);
      addPt(wx, wy, isBot ? zBot : zTop);
    }

    // 5. Bare PCB component footprint outlines (when no 3D component mesh exists)
    for (const pc of compTargets) {
      const isBot = String(pc.side || '').toLowerCase().startsWith('b');
      const b = getBucket(isBot ? 'bot' : 'top', isBot ? (zBot - capOff) : (zTop + capOff), isBot ? -1 : 1, false);
      b.ctx.save();
      b.ctx.fillStyle = 'rgba(250, 204, 21, 0.18)';
      b.ctx.strokeStyle = '#FACC15';
      b.ctx.lineWidth = Math.max(0.14, 2.0 / scale);
      b.ctx.beginPath();
      if (pc.outline && pc.outline.length >= 3) {
        b.ctx.moveTo(pc.outline[0][0], pc.outline[0][1]);
        for (let k = 1; k < pc.outline.length; k++) b.ctx.lineTo(pc.outline[k][0], pc.outline[k][1]);
        b.ctx.closePath();
      } else if (pc.bbox && pc.bbox.length >= 4) {
        b.ctx.rect(pc.bbox[0], pc.bbox[1], pc.bbox[2] - pc.bbox[0], pc.bbox[3] - pc.bbox[1]);
      } else {
        b.ctx.arc(pc.x, pc.y, 1.2, 0, Math.PI * 2);
      }
      b.ctx.fill();
      b.ctx.stroke();
      b.ctx.fillStyle = '#38BDF8';
      b.ctx.strokeStyle = '#FFFFFF';
      b.ctx.lineWidth = Math.max(0.08, 1.1 / scale);
      for (const pin of pc.pins || []) {
        b.ctx.beginPath();
        b.ctx.arc(pin.x, pin.y, 0.28, 0, Math.PI * 2);
        b.ctx.fill();
        b.ctx.stroke();
      }
      b.ctx.restore();
      b.dirty = true;
      const [wx, wy] = mapXY(pc.x, pc.y);
      addPt(wx, wy, isBot ? zBot : zTop);
    }

    // Upload textured highlight quads to GPU (pooled textures, texSubImage2D on matching dims, no mipmaps)
    if (gl && v3d.texProg && !v3d.contextLost) {
      for (const b of overlayBuckets.values()) {
        if (!b.dirty) continue;
        const entry = b.entry;
        if (entry.gl !== gl) {
          entry.tex = null;
          entry.vbo = null;
          entry.vboKey = '';
          entry.texW = 0;
          entry.texH = 0;
          entry.gl = gl;
        }
        const canSubImage = Boolean(entry.tex && entry.texW === texW && entry.texH === texH);
        entry.tex = v3dUploadCanvasTex(gl, entry.tex, entry.canvas, false, canSubImage);
        entry.texW = texW;
        entry.texH = texH;
        const vboKey = `${xmin},${ymin},${xmax},${ymax}|${align.offX},${align.offY},${align.yFlip}|${b.z}|${b.nz}`;
        if (!entry.vbo || entry.vboKey !== vboKey) {
          if (entry.vbo) gl.deleteBuffer(entry.vbo);
          entry.vbo = makePcb3dQuadVbo(gl, bbox, align, b.z, b.nz);
          entry.vboKey = vboKey;
        }
        v3d.copperOverlays.push({ vbo: entry.vbo, tex: entry.tex, z: b.z, isInner: b.isInner, pooled: true });
      }
      if (viaBarrelPos.length >= 9) {
        const posBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(viaBarrelPos), gl.STATIC_DRAW);
        const normBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(viaBarrelNorm), gl.STATIC_DRAW);
        v3d.viaBarrelMesh = { posBuf, normBuf, count: viaBarrelPos.length / 3, color: [0.22, 0.88, 1.0, 1.0] };
      }
    }

    if (trackCnt || viaCnt || padCnt || zoneCnt || netNames.length) {
      v3d.copperSummary = {
        netNames,
        hitKind: primaryHitKind || (netNames.length ? 'Net' : 'Pad'),
        tracks: trackCnt,
        vias: viaCnt,
        pads: padCnt,
        zones: zoneCnt,
        layers: Array.from(touchedLayers),
        center: sumN > 0 ? [sumX / sumN, sumY / sumN, sumZ / sumN] : null,
      };
    }
    return v3d.copperSummary;
  }

  function render3dNetsList() {
    if (!view3dNetsList) return;
    v3d.netsListDirty = false;
    const focusSnap = captureSidebarListFocus(view3dNetsList);
    bindSidebarListKeyboardNav(view3dNetsList, { selectOnFocus: true });
    const nets = (CP_DATA?.pcb?.nets || []).filter(n => n && n !== '$NONE$');
    if (!nets.length) {
      view3dNetsList.innerHTML = '<div class="cp-empty-state" role="listitem" style="padding:8px;font-size:11px;">No PCB nets loaded.</div>';
      return;
    }
    const q = (view3dNetFilter?.value || '').trim().toLowerCase();
    const selNets = getSelectedNetNameSet();
    const list = q ? nets.filter(n => n.toLowerCase().includes(q)) : nets;
    view3dNetsList.innerHTML = '';
    const frag = document.createDocumentFragment();
    list.slice(0, 600).forEach((n) => {
      const active = selNets.has(n);
      const sw = document.createElement('span');
      sw.className = 'cp-kc-swatch';
      sw.setAttribute('aria-hidden', 'true');
      sw.style.background = netColor(n);

      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = n;

      const { row } = createSidebarListRow({
        rowClass: 'cp-kc-layer-row',
        active,
        itemKey: n,
        attrs: { 'data-3d-net': n },
        title: n,
        ariaState: 'pressed',
        primaryContent: [sw, nm],
        onActivate: (e) => {
          selectEntity('net', n, { hitKind: 'Net', jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
        },
      });
      frag.appendChild(row);
    });
    view3dNetsList.appendChild(frag);
    syncSidebarListRovingTabindex(view3dNetsList, focusSnap ? focusSnap.key : null);
    restoreSidebarListFocus(view3dNetsList, focusSnap);
  }
  function sync3dNetsListSelection() {
    if (!view3dNetsList) return;
    if (v3d.netsListDirty) {
      render3dNetsList();
      return;
    }
    const selNets = getSelectedNetNameSet();
    const rows = view3dNetsList.querySelectorAll('[data-3d-net]');
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      const netName = row.getAttribute('data-3d-net');
      const active = Boolean(netName && selNets.has(netName));
      row.classList.toggle('active', active);
      const btn = row.querySelector('.cp-sb-row-btn');
      if (btn) btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    }
  }
  if (view3dNetFilter) {
    view3dNetFilter.addEventListener('input', () => render3dNetsList());
  }

  function sync3dSelection(shouldFocus = false) {
    v3d.selectedRefs.clear();
    let primaryRef = '';
    for (const s of state.selection) {
      if (s.type === 'comp' && s.id) {
        v3d.selectedRefs.add(s.id);
        if (!primaryRef) primaryRef = s.id;
      } else if (s.type === 'pin' && s.ref) {
        v3d.selectedRefs.add(s.ref);
        if (!primaryRef) primaryRef = s.ref;
      } else if (s.type === 'net' && s.id && CP_DATA) {
        const netPins = ownGet(CP_DATA.edif_nets, s.id) || [];
        for (const np of netPins) {
          if (np.ref) v3d.selectedRefs.add(np.ref);
        }
      }
    }
    syncComponentListSelection(kcCompList, v3d.selectedRefs, 'data-pcb-ref');
    if (!is3dViewMounted()) {
      dispose3dCopperBatches();
      v3d.copperOverlayDirty = state.selection.length > 0;
      v3d.selectionUiDirty = true;
      return;
    }
    v3d.selectionUiDirty = false;
    const copper = build3dCopperOverlay();
    render3dProperties();
    if (v3d.compListDirty) render3dComponentList();
    else syncComponentListSelection(view3dCompList, v3d.selectedRefs, 'data-3d-ref');
    sync3dNetsListSelection();
    if (shouldFocus && primaryRef) {
      focus3dComponent(primaryRef);
    } else if (shouldFocus && copper && copper.center && Number.isFinite(copper.center[0]) && Number.isFinite(copper.center[1]) && Number.isFinite(copper.center[2])) {
      v3d.tgt.tx = copper.center[0];
      v3d.tgt.ty = copper.center[1];
      v3d.tgt.tz = copper.center[2];
      request3dRender();
    } else {
      request3dRender();
    }
  }

  function render3dProperties() {
    if (!view3dProps || !view3dPropsType) return;
    const m = v3d.model;
    const sc = v3d.pcbScene;
    if (!m && !sc) {
      view3dPropsType.textContent = '3D Model';
      view3dProps.innerHTML = '<div class="cp-empty-state">No PCB or 3D model loaded.<br/>Open <strong>Add new files</strong> to load PCB fabrication files or an optional 3D model file.</div>';
      return;
    }

    const row = (k, v) => `<div class="cp-prop-row"><span class="cp-prop-k">${escHtml(k)}</span><span class="cp-prop-v" title="${escHtml(v)}">${escHtml(v)}</span></div>`;
    const primaryRef = Array.from(v3d.selectedRefs)[0] || '';
    const selComp = primaryRef ? v3d.compMap[primaryRef] : null;
    const selPcbComp = (!selComp && primaryRef && compByRef) ? ownGet(compByRef, primaryRef) : null;
    const cu = v3d.copperSummary;

    const buildModelBlock = (openByDefault) => {
      if (!m && sc) {
        const layers = CP_DATA?.pcb?.layers || [];
        const cuCount = layers.filter(l => l.group === 'copper').length;
        const compsCount = (CP_DATA?.pcb?.components || []).length;
        let s = `<details class="cp-prop-grp"${openByDefault ? ' open' : ''}><summary>Bare PCB 3D</summary>`;
        s += row('Mode', 'Simulated Bare PCB');
        s += row('Width (X)', `${sc.bbox.size[0].toFixed(2)} mm`);
        s += row('Length (Y)', `${sc.bbox.size[1].toFixed(2)} mm`);
        s += row('Thickness (Z)', `${sc.bbox.size[2].toFixed(2)} mm`);
        s += row('Copper Layers', String(cuCount));
        s += row('Total Layers', String(layers.length));
        if (sc.barrelCount > 0) s += row('Drilled Holes', String(sc.barrelCount));
        if (compsCount > 0) s += row('Footprints', String(compsCount));
        s += `</details>`;
        return s;
      }
      let s = `<details class="cp-prop-grp"${openByDefault ? ' open' : ''}><summary>${sc ? '3D Model + Bare PCB' : '3D Model'}</summary>`;
      s += row('Format', m.format);
      s += row('Source', m.source);
      s += row('Width (X)', `${m.bbox.size[0].toFixed(2)} mm`);
      s += row('Length (Y)', `${m.bbox.size[1].toFixed(2)} mm`);
      s += row('Height (Z)', `${m.bbox.size[2].toFixed(2)} mm`);
      s += row('Triangles', m.stats.triangles.toLocaleString());
      s += row('Vertices', m.stats.vertices.toLocaleString());
      s += row('Parts / Meshes', String(m.stats.parts));
      s += row('Materials', String(m.stats.materials));
      if (sc) s += row('PCB Enrichment', 'Active (Layers + Copper)');
      const modeLabel = m.spatialMapping?.mode === 'native-refdes'
        ? 'Native 3D RefDes'
        : m.spatialMapping?.mode === 'pcb-xy-spatial'
          ? 'PCB XY Spatial'
          : m.spatialMapping?.mode === 'ipc356-xy-spatial'
            ? 'IPC-D-356 XY'
            : 'Standalone';
      s += row('Cross-Probe', modeLabel);
      s += row('3D Components', String(m.components.length));
      if (m.spatialMapping?.totalPcbComps > 0) {
        s += row('PCB Matched', `${m.spatialMapping.matchedCount} / ${m.spatialMapping.totalPcbComps}`);
      }
      const metaEntries = Object.entries(m.metadata || {}).filter(([, val]) => val !== '' && val !== null && val !== undefined);
      for (const [k, v] of metaEntries) s += row(k, String(v));
      if (m.notes && m.notes.length) {
        s += `<div style="padding:6px 8px;color:var(--ink-muted,#9CA3AF);font-size:11px;line-height:1.4;">${m.notes.map((n) => escHtml(n)).join('<br/>')}</div>`;
      }
      s += `</details>`;
      return s;
    };

    let html = '';
    if (cu) {
      const cuTitle = cu.hitKind && /^(Track|Via|Pad|Zone)$/i.test(cu.hitKind)
        ? `${cu.hitKind} · ${cu.netNames[0] || ''}`
        : `Track / Via / Pad / Zone`;
      html += `<details class="cp-prop-grp" open><summary>${escHtml(cuTitle)}</summary>`;
      if (cu.netNames.length) html += row('Net', cu.netNames.join(', '));
      html += row('Tracks', String(cu.tracks));
      html += row('Vias', String(cu.vias));
      html += row('Pads', String(cu.pads));
      html += row('Zones', String(cu.zones));
      if (cu.layers.length) html += row('Layers', cu.layers.join(', '));
      html += `</details>`;
    }

    if (selComp) {
      const b = selComp.bbox;
      const dx = (b[3] - b[0]).toFixed(2);
      const dy = (b[4] - b[1]).toFixed(2);
      const dz = (b[5] - b[2]).toFixed(2);
      const bomEntry = CP_DATA?.bom ? ownGet(CP_DATA.bom, selComp.refdes) : null;
      const pcbComp = compByRef ? ownGet(compByRef, selComp.refdes) : null;
      html += `<details class="cp-prop-grp" open><summary>Component · ${escHtml(selComp.refdes)}</summary>`;
      html += row('RefDes', selComp.refdes);
      html += row('Side', selComp.side === 'bottom' ? 'Bottom' : 'Top');
      html += row('Mapping', selComp.native ? 'Native 3D RefDes' : 'PCB Spatial Alignment');
      if (selComp.packageName) html += row('3D Package', selComp.packageName);
      html += row('Center X', `${selComp.center[0].toFixed(2)} mm`);
      html += row('Center Y', `${selComp.center[1].toFixed(2)} mm`);
      html += row('Center Z', `${selComp.center[2].toFixed(2)} mm`);
      html += row('Size (W×H×D)', `${dx} × ${dy} × ${dz} mm`);
      if (selComp.triangleCount > 0) html += row('Triangles', selComp.triangleCount.toLocaleString());
      if (bomEntry?.value) html += row('Value', bomEntry.value);
      if (bomEntry?.mpn) html += row('MPN', bomEntry.mpn);
      if (bomEntry?.mfg) html += row('Manufacturer', bomEntry.mfg);
      if (pcbComp?.pkg || bomEntry?.package) html += row('Footprint', pcbComp?.pkg || bomEntry?.package);
      if (bomEntry?.status) html += row('Status', bomEntry.status);
      if (pcbComp?.pins?.length) html += row('Pins', String(pcbComp.pins.length));
      html += `</details>`;
    } else if (selPcbComp) {
      const bomEntry = CP_DATA?.bom ? ownGet(CP_DATA.bom, selPcbComp.refdes) : null;
      html += `<details class="cp-prop-grp" open><summary>Footprint · ${escHtml(selPcbComp.refdes)}</summary>`;
      html += row('RefDes', selPcbComp.refdes);
      html += row('Side', String(selPcbComp.side || '').toLowerCase().startsWith('b') ? 'Bottom' : 'Top');
      html += row('Position X', `${Number(selPcbComp.x || 0).toFixed(2)} mm`);
      html += row('Position Y', `${Number(selPcbComp.y || 0).toFixed(2)} mm`);
      if (selPcbComp.pkg || bomEntry?.package) html += row('Footprint', selPcbComp.pkg || bomEntry?.package);
      if (bomEntry?.value) html += row('Value', bomEntry.value);
      if (bomEntry?.mpn) html += row('MPN', bomEntry.mpn);
      if (bomEntry?.mfg) html += row('Manufacturer', bomEntry.mfg);
      if (selPcbComp.pins?.length) html += row('Pins', String(selPcbComp.pins.length));
      html += `</details>`;
    }

    const hasFocus = Boolean(selComp || selPcbComp || cu);
    html += buildModelBlock(!hasFocus);
    view3dPropsType.textContent = selComp
      ? `Component · ${selComp.refdes}`
      : selPcbComp
        ? `Footprint · ${selPcbComp.refdes}`
        : cu
          ? `${cu.hitKind || 'Net'} · ${cu.netNames[0] || ''}`
          : m
            ? `3D Model · ${m.format}`
            : 'Bare PCB 3D';
    view3dProps.innerHTML = html;
  }

  function renderComponentListInto(listEl, filterEl, selectedRefs, dataAttr, onSelectComp) {
    if (!listEl) return;
    const focusSnap = captureSidebarListFocus(listEl);
    bindSidebarListKeyboardNav(listEl, { selectOnFocus: true });
    const m = v3d.model;
    const rawList = (m && m.components && m.components.length)
      ? m.components.map((c) => ({ refdes: c.refdes, side: c.side, pkg: c.packageName || (c.native ? '3D' : 'XY') }))
      : (CP_DATA?.pcb?.components || []).map((c) => ({ refdes: c.refdes, side: String(c.side || '').toLowerCase().startsWith('b') ? 'bottom' : 'top', pkg: c.pkg || 'PCB' }));
    if (!rawList.length) {
      listEl.innerHTML = '<div class="cp-empty-state" role="listitem" style="padding:8px;font-size:11px;">No named or mapped components loaded.</div>';
      return;
    }
    const q = (filterEl?.value || '').trim().toLowerCase();
    const list = q
      ? rawList.filter((c) => c.refdes.toLowerCase().includes(q) || (c.pkg || '').toLowerCase().includes(q))
      : rawList;
    listEl.innerHTML = '';
    const frag = document.createDocumentFragment();
    list.forEach((c) => {
      const active = selectedRefs.has(c.refdes);
      const sideBadge = c.side === 'bottom' ? 'B' : 'T';

      const arr = document.createElement('span');
      arr.className = 'cp-kc-arrow';
      arr.setAttribute('aria-hidden', 'true');
      arr.textContent = sideBadge;

      const nm = document.createElement('span');
      nm.className = 'cp-kc-lname';
      nm.textContent = c.refdes;

      const pkg = document.createElement('span');
      pkg.className = 'cp-meta-muted';
      pkg.style.fontSize = '10px';
      pkg.style.overflow = 'hidden';
      pkg.style.textOverflow = 'ellipsis';
      pkg.style.whiteSpace = 'nowrap';
      pkg.style.maxWidth = '96px';
      pkg.textContent = c.pkg;

      const { row } = createSidebarListRow({
        rowClass: 'cp-kc-layer-row',
        active,
        itemKey: c.refdes,
        attrs: { [dataAttr]: c.refdes },
        title: `${c.refdes}${c.pkg ? ' · ' + c.pkg : ''}`,
        ariaState: 'pressed',
        primaryContent: [arr, nm, pkg],
        onActivate: (e) => {
          if (typeof onSelectComp === 'function') onSelectComp(c.refdes, e);
        },
      });
      frag.appendChild(row);
    });
    listEl.appendChild(frag);
    syncSidebarListRovingTabindex(listEl, focusSnap ? focusSnap.key : null);
    restoreSidebarListFocus(listEl, focusSnap);
  }

  function syncComponentListSelection(listEl, selectedRefs, dataAttr) {
    if (!listEl) return;
    const rows = listEl.querySelectorAll('[' + dataAttr + ']');
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      const ref = row.getAttribute(dataAttr);
      const active = Boolean(ref && selectedRefs.has(ref));
      row.classList.toggle('active', active);
      const btn = row.querySelector('.cp-sb-row-btn');
      if (btn) btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    }
  }

  function renderPcbComponentList() {
    renderComponentListInto(kcCompList, kcCompFilter, v3d.selectedRefs, 'data-pcb-ref', (ref, e) => {
      selectEntity('comp', ref, { jumpSchPage: true, multi: !!e.shiftKey });
      if (!e.shiftKey) focusSelectionOnPcb();
    });
  }

  function render3dComponentList() {
    v3d.compListDirty = false;
    renderComponentListInto(view3dCompList, view3dCompFilter, v3d.selectedRefs, 'data-3d-ref', (ref, e) => {
      selectEntity('comp', ref, { jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
      focus3dComponent(ref);
    });
  }

  function renderArComponentList() {
    arCompListDirty = false;
    renderComponentListInto(arCompList, arCompFilter, v3d.selectedRefs, 'data-ar-ref', (ref, e) => {
      selectEntity('comp', ref, { jumpSchPage: true, multi: !!e.shiftKey, fromAr: true });
    });
  }

  if (kcCompFilter) {
    kcCompFilter.addEventListener('input', () => renderPcbComponentList());
  }
  if (view3dCompFilter) {
    view3dCompFilter.addEventListener('input', () => render3dComponentList());
  }
  if (arCompFilter) {
    arCompFilter.addEventListener('input', () => renderArComponentList());
  }

  function render3dFrame() {
    update3dViewCube();
    if (v3d.contextLost) {
      arm3dStallWatchdog('contextLost');
      return;
    }
    const gl = v3d.gl;
    if (!gl || !v3d.prog || !view3dCanvas) return;
    if (gl.isContextLost && gl.isContextLost()) {
      v3d.contextLost = true;
      arm3dStallWatchdog('gl.isContextLost');
      return;
    }
    const w = view3dCanvas.width, h = view3dCanvas.height;
    if (w <= 0 || h <= 0) return;

    arm3dStallWatchdog('render3dFrame');
    try {
    if (v3d.copperOverlayDirty && is3dViewMounted()) {
      build3dCopperOverlay();
      render3dProperties();
    }

    gl.viewport(0, 0, w, h);
    const theme = document.documentElement.getAttribute('data-theme');
    if (theme === 'light') gl.clearColor(0.95, 0.96, 0.98, 1);
    else if (theme === 'papal') gl.clearColor(0.99, 0.96, 0.85, 1);
    else gl.clearColor(0.085, 0.092, 0.105, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (!has3dScene()) return;

    const c = v3d.cur;
    const rx = qRotVec(c.q, [1, 0, 0]);
    const ry = qRotVec(c.q, [0, 1, 0]);
    const rz = qRotVec(c.q, [0, 0, 1]);
    const camPos = [
      c.tx + rz[0] * c.dist,
      c.ty + rz[1] * c.dist,
      c.tz + rz[2] * c.dist,
    ];
    // Direct orthonormal quaternion view matrix (zero pole singularities / zero 180-deg flips!)
    const viewMat = _v3dViewMat;
    viewMat[0] = rx[0]; viewMat[1] = ry[0]; viewMat[2] = rz[0]; viewMat[3] = 0;
    viewMat[4] = rx[1]; viewMat[5] = ry[1]; viewMat[6] = rz[1]; viewMat[7] = 0;
    viewMat[8] = rx[2]; viewMat[9] = ry[2]; viewMat[10] = rz[2]; viewMat[11] = 0;
    viewMat[12] = -(rx[0]*camPos[0] + rx[1]*camPos[1] + rx[2]*camPos[2]);
    viewMat[13] = -(ry[0]*camPos[0] + ry[1]*camPos[1] + ry[2]*camPos[2]);
    viewMat[14] = -(rz[0]*camPos[0] + rz[1]*camPos[1] + rz[2]*camPos[2]);
    viewMat[15] = 1;

    const aspect = w / Math.max(h, 1);
    const near = Math.max(0.05, c.dist * 0.01);
    const far = Math.max(c.dist + v3d.radius * 8, 500);
    const fov = 36 * Math.PI / 180;
    const pMat = v3dPerspective(fov, aspect, near, far, _v3dPMat);
    const oHalfH = c.dist * Math.tan(fov * 0.5);
    const oMat = v3dOrtho(oHalfH, aspect, -far, far, _v3dOMat);
    const projMat = _v3dProjMat;
    const ob = c.ortho;
    for (let i = 0; i < 16; i++) projMat[i] = pMat[i] * (1 - ob) + oMat[i] * ob;

    const mvp = v3dMat4Mul(projMat, viewMat, _v3dMvpMat);
    v3d.lastViewProj = mvp;
    v3d.lastInvViewProj = v3dInvertMat4(mvp, _v3dInvMat);

    gl.useProgram(v3d.prog);
    gl.uniformMatrix4fv(v3d.loc.uMVP, false, mvp);
    gl.uniform3f(v3d.loc.uCamPos, camPos[0], camPos[1], camPos[2]);
    gl.uniform1f(v3d.loc.uXray, c.xray);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);

    const hasSel = v3d.selectedRefs.size > 0;
    const isXrayPass = c.xray > 0.02;
    const sc = v3d.pcbScene;
    const boardSubVis = !sc || is3dLayerVis(V3D_BOARD_KEY);

    const drawSimpleMesh = (meshObj, xrayVal) => {
      if (!meshObj || !meshObj.count) return;
      gl.useProgram(v3d.prog);
      gl.uniformMatrix4fv(v3d.loc.uMVP, false, mvp);
      gl.uniform3f(v3d.loc.uCamPos, camPos[0], camPos[1], camPos[2]);
      gl.uniform1f(v3d.loc.uXray, xrayVal);
      gl.uniform4f(v3d.loc.uColor, meshObj.color[0], meshObj.color[1], meshObj.color[2], meshObj.color[3]);
      gl.uniform1f(v3d.loc.uHighlight, 0.0);
      gl.uniform1f(v3d.loc.uDim, 0.0);
      gl.bindBuffer(gl.ARRAY_BUFFER, meshObj.posBuf);
      gl.enableVertexAttribArray(v3d.loc.aPos);
      gl.vertexAttribPointer(v3d.loc.aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, meshObj.normBuf);
      gl.enableVertexAttribArray(v3d.loc.aNorm);
      gl.vertexAttribPointer(v3d.loc.aNorm, 3, gl.FLOAT, false, 0, 0);
      if (v3d.loc.aVCol >= 0) {
        gl.disableVertexAttribArray(v3d.loc.aVCol);
        gl.vertexAttrib3f(v3d.loc.aVCol, 1, 1, 1);
      }
      gl.uniform1f(v3d.loc.uUseVCol, 0.0);
      gl.drawArrays(gl.TRIANGLES, 0, meshObj.count);
    };

    const drawTexQuad = (vbo, tex, alpha, xrayVal, metallic, dimVal) => {
      if (!v3d.texProg || !vbo || !tex) return;
      gl.useProgram(v3d.texProg);
      gl.uniformMatrix4fv(v3d.texLoc.uMVP, false, mvp);
      gl.uniform3f(v3d.texLoc.uCamPos, camPos[0], camPos[1], camPos[2]);
      gl.uniform1f(v3d.texLoc.uAlpha, alpha);
      gl.uniform1f(v3d.texLoc.uXray, xrayVal);
      gl.uniform1f(v3d.texLoc.uMetallic, metallic);
      gl.uniform1f(v3d.texLoc.uDim, dimVal);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.uniform1i(v3d.texLoc.uTex, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      const stride = 32; // 8 floats
      gl.enableVertexAttribArray(v3d.texLoc.aPos);
      gl.vertexAttribPointer(v3d.texLoc.aPos, 3, gl.FLOAT, false, stride, 0);
      gl.enableVertexAttribArray(v3d.texLoc.aNorm);
      gl.vertexAttribPointer(v3d.texLoc.aNorm, 3, gl.FLOAT, false, stride, 12);
      gl.enableVertexAttribArray(v3d.texLoc.aUV);
      gl.vertexAttribPointer(v3d.texLoc.aUV, 2, gl.FLOAT, false, stride, 24);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
    };

    const bindBatch = (b) => {
      gl.uniform4f(v3d.loc.uColor, 1.0, 1.0, 1.0, b.alpha);
      gl.bindBuffer(gl.ARRAY_BUFFER, b.posBuf);
      gl.vertexAttribPointer(v3d.loc.aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, b.normBuf);
      gl.vertexAttribPointer(v3d.loc.aNorm, 3, gl.FLOAT, false, 0, 0);
      if (v3d.loc.aVCol >= 0) {
        gl.bindBuffer(gl.ARRAY_BUFFER, b.colBuf);
        gl.vertexAttribPointer(v3d.loc.aVCol, 3, gl.FLOAT, false, 0, 0);
      }
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b.idxBuf);
    };

    // 1. Uploaded 3D model meshes (batched static VBOs with indexed highlight slices)
    const modelActive = Boolean(v3d.gpuBatches.length && v3d.showModel3d);
    if (modelActive) {
      const activeHoverRef = (v3d.hoverRef && !v3d.selectedRefs.has(v3d.hoverRef)) ? v3d.hoverRef : '';
      const hasActiveHighlight = hasSel || Boolean(activeHoverRef);

      gl.enableVertexAttribArray(v3d.loc.aPos);
      gl.enableVertexAttribArray(v3d.loc.aNorm);
      if (v3d.loc.aVCol >= 0) {
        gl.enableVertexAttribArray(v3d.loc.aVCol);
        gl.uniform1f(v3d.loc.uUseVCol, 1.0);
      } else {
        gl.uniform1f(v3d.loc.uUseVCol, 0.0);
      }

      if (isXrayPass) {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(false);
      } else {
        gl.disable(gl.BLEND);
        gl.depthMask(true);
      }

      if (!hasActiveHighlight) {
        gl.uniform1f(v3d.loc.uHighlight, 0.0);
        gl.uniform1f(v3d.loc.uDim, 0.0);
        for (let bi = 0; bi < v3d.gpuBatches.length; bi++) {
          const b = v3d.gpuBatches[bi];
          if (b.isBoard && !boardSubVis) continue;
          bindBatch(b);
          gl.drawElements(gl.TRIANGLES, b.count, b.idxType, 0);
        }
      } else {
        const numBatches = v3d.gpuBatches.length;
        const exclByBatch = new Array(numBatches);
        const hoverByBatch = new Array(numBatches);
        const selByBatch = new Array(numBatches);
        let anySelectedSlices = false;

        if (hasSel) {
          for (const ref of v3d.selectedRefs) {
            const slices = v3d.refRanges[ref];
            if (!slices) continue;
            for (let si = 0; si < slices.length; si++) {
              const s = slices[si];
              if (!selByBatch[s.batchIdx]) selByBatch[s.batchIdx] = [];
              selByBatch[s.batchIdx].push(s);
              if (!exclByBatch[s.batchIdx]) exclByBatch[s.batchIdx] = [];
              exclByBatch[s.batchIdx].push([s.indexOffset, s.indexOffset + s.indexCount]);
              anySelectedSlices = true;
            }
          }
        }
        if (activeHoverRef) {
          const slices = v3d.refRanges[activeHoverRef];
          if (slices) {
            for (let si = 0; si < slices.length; si++) {
              const s = slices[si];
              if (!hoverByBatch[s.batchIdx]) hoverByBatch[s.batchIdx] = [];
              hoverByBatch[s.batchIdx].push(s);
              if (!exclByBatch[s.batchIdx]) exclByBatch[s.batchIdx] = [];
              exclByBatch[s.batchIdx].push([s.indexOffset, s.indexOffset + s.indexCount]);
            }
          }
        }

        const baseDim = hasSel ? 0.55 : 0.0;
        // Pass 1: unselected complement intervals + hovered slice
        for (let bi = 0; bi < numBatches; bi++) {
          const b = v3d.gpuBatches[bi];
          if (b.isBoard && !boardSubVis) continue;
          const compl = compute3dComplementRanges(b.count, exclByBatch[bi]);
          const hovSlices = hoverByBatch[bi];
          if (!compl.length && (!hovSlices || !hovSlices.length)) continue;
          bindBatch(b);
          if (compl.length) {
            gl.uniform1f(v3d.loc.uHighlight, 0.0);
            gl.uniform1f(v3d.loc.uDim, baseDim);
            for (let ci = 0; ci < compl.length; ci++) {
              gl.drawElements(gl.TRIANGLES, compl[ci][1], b.idxType, compl[ci][0] * b.idxBytes);
            }
          }
          if (hovSlices && hovSlices.length) {
            gl.uniform1f(v3d.loc.uHighlight, 0.45);
            gl.uniform1f(v3d.loc.uDim, baseDim);
            for (let hi = 0; hi < hovSlices.length; hi++) {
              const s = hovSlices[hi];
              gl.drawElements(gl.TRIANGLES, s.indexCount, b.idxType, s.indexOffset * b.idxBytes);
            }
          }
        }

        // Pass 2: selected slices
        if (anySelectedSlices) {
          if (isXrayPass) gl.depthMask(true);
          gl.uniform1f(v3d.loc.uHighlight, 1.0);
          gl.uniform1f(v3d.loc.uDim, 0.0);
          for (let bi = 0; bi < numBatches; bi++) {
            const selSlices = selByBatch[bi];
            if (!selSlices || !selSlices.length) continue;
            const b = v3d.gpuBatches[bi];
            if (b.isBoard && !boardSubVis) continue;
            bindBatch(b);
            for (let si = 0; si < selSlices.length; si++) {
              const s = selSlices[si];
              gl.drawElements(gl.TRIANGLES, s.indexCount, b.idxType, s.indexOffset * b.idxBytes);
            }
          }
        }
      }

      if (isXrayPass) {
        gl.depthMask(true);
        gl.disable(gl.BLEND);
      }
    }

    // 2. Simulated Bare PCB 3D scene (standalone or enriching the 3D model)
    if (sc) {
      const anyDrillVis = (CP_DATA?.pcb?.layers || []).some(l => l.group === 'drill' && is3dLayerVis(l.name));
      const pcbDim = (hasSel || v3d.copperOverlays.length > 0 || v3d.copperBatches.length > 0) ? 0.38 : 0.0;
      const modelProvidesBoard = Boolean(modelActive && sc.hasModelBoardMesh);

      // Plated drill barrels stay solid even in X-Ray (just like VisualGerber)
      if (sc.barrelMesh && anyDrillVis) {
        gl.disable(gl.BLEND);
        gl.depthMask(true);
        drawSimpleMesh(sc.barrelMesh, 0.0);
      }

      // FR-4 board edge side walls (only when Board FR-4 is visible and 3D model isn't supplying a board body)
      if (sc.edgeMesh && boardSubVis && !modelProvidesBoard) {
        if (isXrayPass) {
          gl.enable(gl.BLEND);
          gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
          gl.depthMask(false);
          drawSimpleMesh(sc.edgeMesh, c.xray);
          gl.depthMask(true);
          gl.disable(gl.BLEND);
        } else {
          gl.disable(gl.BLEND);
          gl.depthMask(true);
          drawSimpleMesh(sc.edgeMesh, 0.0);
        }
      }

      // Inner copper layers (drawn as crisp metallic planes inside the board thickness)
      if (sc.innerSheets.length) {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(!isXrayPass && !boardSubVis);
        for (const sh of sc.innerSheets) {
          if (!is3dLayerVis(sh.name) || !sh.tex) continue;
          const isAct = sh.name === v3d.pcbActiveLayer;
          drawTexQuad(sh.vbo, sh.tex, isAct ? 1.0 : 0.92, 0.0, 0.85, pcbDim);
        }
        gl.depthMask(true);
        gl.disable(gl.BLEND);
      }

      // Top & Bottom composited PCB surfaces (solder mask + copper + ENIG pads + silkscreen + punched holes)
      if (sc.hasModelBoardMesh) {
        gl.enable(gl.POLYGON_OFFSET_FILL);
        gl.polygonOffset(-1.0, -1.0);
      }
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(!isXrayPass);
      // Order back-to-front relative to camera Z direction for clean X-Ray transparency
      if (rz[2] >= 0) {
        drawTexQuad(sc.botVbo, sc.botTex, 1.0, c.xray, 0.55, pcbDim);
        drawTexQuad(sc.topVbo, sc.topTex, 1.0, c.xray, 0.55, pcbDim);
      } else {
        drawTexQuad(sc.topVbo, sc.topTex, 1.0, c.xray, 0.55, pcbDim);
        drawTexQuad(sc.botVbo, sc.botTex, 1.0, c.xray, 0.55, pcbDim);
      }
      gl.depthMask(true);
      gl.disable(gl.BLEND);
      if (sc.hasModelBoardMesh) {
        gl.disable(gl.POLYGON_OFFSET_FILL);
      }
    }

    if (v3d.viaBarrelMesh) {
      gl.disable(gl.BLEND);
      gl.depthMask(true);
      drawSimpleMesh(v3d.viaBarrelMesh, 0.0);
    }

    if (v3d.texProg && v3d.copperOverlays.length) {
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(-2.0, -2.0);
      gl.depthMask(false);
      if (isXrayPass) gl.disable(gl.DEPTH_TEST);
      for (const ov of v3d.copperOverlays) {
        drawTexQuad(ov.vbo, ov.tex, 1.0, 0.0, 0.35, 0.0);
      }
      if (isXrayPass) gl.enable(gl.DEPTH_TEST);
      gl.depthMask(true);
      gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.disable(gl.BLEND);
    }

    if (v3d.lineProg && v3d.copperBatches.length) {
      gl.useProgram(v3d.lineProg);
      gl.uniformMatrix4fv(v3d.lineLoc.uMVP, false, mvp);
      gl.disable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      for (const batch of v3d.copperBatches) {
        if (!batch.count) continue;
        if (!batch.vbo && batch.verts) {
          batch.vbo = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, batch.vbo);
          gl.bufferData(gl.ARRAY_BUFFER, batch.verts, gl.STATIC_DRAW);
          batch.verts = null;
        }
        if (!batch.vbo) continue;
        gl.bindBuffer(gl.ARRAY_BUFFER, batch.vbo);
        gl.enableVertexAttribArray(v3d.lineLoc.aPos);
        gl.vertexAttribPointer(v3d.lineLoc.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.uniform4f(v3d.lineLoc.uColor, batch.color[0], batch.color[1], batch.color[2], batch.color[3]);
        gl.drawArrays(gl.LINES, 0, batch.count);
      }
      gl.disable(gl.BLEND);
      gl.enable(gl.DEPTH_TEST);
    }

    if (modelActive && v3d.lineProg && v3d.boxVbo && (v3d.selectedRefs.size > 0 || v3d.hoverRef)) {
      gl.useProgram(v3d.lineProg);
      gl.uniformMatrix4fv(v3d.lineLoc.uMVP, false, mvp);
      gl.disable(gl.DEPTH_TEST);
      const drawBox = (b, rgba) => {
        const pad = 0.25;
        const x0 = b[0] - pad, y0 = b[1] - pad, z0 = b[2] - pad;
        const x1 = b[3] + pad, y1 = b[4] + pad, z1 = b[5] + pad;
        const v = _v3dBoxVerts;
        v[0]=x0;v[1]=y0;v[2]=z0; v[3]=x1;v[4]=y0;v[5]=z0;   v[6]=x1;v[7]=y0;v[8]=z0; v[9]=x1;v[10]=y1;v[11]=z0;
        v[12]=x1;v[13]=y1;v[14]=z0; v[15]=x0;v[16]=y1;v[17]=z0; v[18]=x0;v[19]=y1;v[20]=z0; v[21]=x0;v[22]=y0;v[23]=z0;
        v[24]=x0;v[25]=y0;v[26]=z1; v[27]=x1;v[28]=y0;v[29]=z1; v[30]=x1;v[31]=y0;v[32]=z1; v[33]=x1;v[34]=y1;v[35]=z1;
        v[36]=x1;v[37]=y1;v[38]=z1; v[39]=x0;v[40]=y1;v[41]=z1; v[42]=x0;v[43]=y1;v[44]=z1; v[45]=x0;v[46]=y0;v[47]=z1;
        v[48]=x0;v[49]=y0;v[50]=z0; v[51]=x0;v[52]=y0;v[53]=z1; v[54]=x1;v[55]=y0;v[56]=z0; v[57]=x1;v[58]=y0;v[59]=z1;
        v[60]=x1;v[61]=y1;v[62]=z0; v[63]=x1;v[64]=y1;v[65]=z1; v[66]=x0;v[67]=y1;v[68]=z0; v[69]=x0;v[70]=y1;v[71]=z1;
        gl.bindBuffer(gl.ARRAY_BUFFER, v3d.boxVbo);
        gl.bufferData(gl.ARRAY_BUFFER, v, gl.DYNAMIC_DRAW);
        gl.enableVertexAttribArray(v3d.lineLoc.aPos);
        gl.vertexAttribPointer(v3d.lineLoc.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.uniform4f(v3d.lineLoc.uColor, rgba[0], rgba[1], rgba[2], rgba[3]);
        gl.drawArrays(gl.LINES, 0, 24);
      };
      if (v3d.hoverRef && v3d.compMap[v3d.hoverRef] && !v3d.selectedRefs.has(v3d.hoverRef)) {
        drawBox(v3d.compMap[v3d.hoverRef].bbox, [0.98, 0.78, 0.25, 0.95]);
      }
      for (const ref of v3d.selectedRefs) {
        const comp = v3d.compMap[ref];
        if (comp) drawBox(comp.bbox, [0.22, 0.85, 1.0, 1.0]);
      }
      gl.enable(gl.DEPTH_TEST);
    }
    render3dRulerOverlay();
    clear3dStallWatchdog();
    } catch (err) {
      console.error('[xprobe] 3D render error, recovering:', err);
      recover3dViewer('render-exception');
    }
  }

  function step3dAnimation(ts) {
    v3d.rafId = 0;
    const dt = v3d.lastTs ? Math.min(0.05, (ts - v3d.lastTs) / 1000) : 0.016;
    v3d.lastTs = ts;
    const alpha = 1 - Math.exp(-dt * 11.5);

    const cur = v3d.cur, tgt = v3d.tgt;
    cur.q = qSlerp(cur.q, tgt.q, alpha);
    cur.dist += (tgt.dist - cur.dist) * alpha;
    cur.tx += (tgt.tx - cur.tx) * alpha;
    cur.ty += (tgt.ty - cur.ty) * alpha;
    cur.tz += (tgt.tz - cur.tz) * alpha;
    cur.ortho += (tgt.ortho - cur.ortho) * alpha;
    cur.xray += (tgt.xray - cur.xray) * alpha;

    const qDot = Math.abs(cur.q[0]*tgt.q[0] + cur.q[1]*tgt.q[1] + cur.q[2]*tgt.q[2] + cur.q[3]*tgt.q[3]);
    const settled =
      (1 - qDot) < 1e-6 &&
      Math.abs(tgt.dist - cur.dist) < 1e-3 &&
      Math.abs(tgt.tx - cur.tx) < 1e-3 &&
      Math.abs(tgt.ty - cur.ty) < 1e-3 &&
      Math.abs(tgt.tz - cur.tz) < 1e-3 &&
      Math.abs(tgt.ortho - cur.ortho) < 1e-4 &&
      Math.abs(tgt.xray - cur.xray) < 1e-4;

    if (settled) {
      cur.q = tgt.q.slice();
      cur.dist = tgt.dist;
      cur.tx = tgt.tx;
      cur.ty = tgt.ty;
      cur.tz = tgt.tz;
      cur.ortho = tgt.ortho;
      cur.xray = tgt.xray;
    }

    render3dFrame();

    if (!settled) {
      v3d.rafId = requestAnimationFrame(step3dAnimation);
    } else {
      v3d.lastTs = 0;
    }
  }

  function request3dRender() {
    if (!v3d.rafId) {
      v3d.lastTs = 0;
      v3d.rafId = requestAnimationFrame(step3dAnimation);
    }
  }

  function project3dToScreen(x, y, z, w, h) {
    const m = v3d.lastViewProj;
    if (!m) return null;
    const cx = m[0] * x + m[4] * y + m[8] * z + m[12];
    const cy = m[1] * x + m[5] * y + m[9] * z + m[13];
    const cz = m[2] * x + m[6] * y + m[10] * z + m[14];
    const cw = m[3] * x + m[7] * y + m[11] * z + m[15];
    if (Math.abs(cw) < 1e-6 || cw < 0) return null;
    const ndcX = cx / cw;
    const ndcY = cy / cw;
    const ndcZ = cz / cw;
    if (!Number.isFinite(ndcX) || !Number.isFinite(ndcY) || ndcZ < -1.5 || ndcZ > 1.5) return null;
    return [(ndcX * 0.5 + 0.5) * w, (0.5 - ndcY * 0.5) * h];
  }

  function ensure3dMeshBbox(m) {
    if (m._rulerBbox) return m._rulerBbox;
    const pos = m.positions;
    if (!pos || pos.length < 3) return null;
    let x0 = Infinity, y0 = Infinity, z0 = Infinity;
    let x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let i = 0; i < pos.length; i += 3) {
      const x = pos[i], y = pos[i + 1], z = pos[i + 2];
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (z < z0) z0 = z; if (z > z1) z1 = z;
    }
    m._rulerBbox = [x0, y0, z0, x1, y1, z1];
    return m._rulerBbox;
  }

  function pick3dPointAt(clientX, clientY) {
    if (!v3d.lastInvViewProj || !view3dVp) return null;
    const rect = getCached3dRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const ndcX = ((clientX - rect.left) / rect.width) * 2 - 1;
    const ndcY = 1 - ((clientY - rect.top) / rect.height) * 2;
    const unproj = (x, y, z) => {
      const m = v3d.lastInvViewProj;
      const ox = m[0] * x + m[4] * y + m[8] * z + m[12];
      const oy = m[1] * x + m[5] * y + m[9] * z + m[13];
      const oz = m[2] * x + m[6] * y + m[10] * z + m[14];
      const ow = m[3] * x + m[7] * y + m[11] * z + m[15] || 1;
      return [ox / ow, oy / ow, oz / ow];
    };
    const pNear = unproj(ndcX, ndcY, -1);
    const pFar = unproj(ndcX, ndcY, 1);
    const dx = pFar[0] - pNear[0], dy = pFar[1] - pNear[1], dz = pFar[2] - pNear[2];
    const len = Math.hypot(dx, dy, dz) || 1;
    const ox = pNear[0], oy = pNear[1], oz = pNear[2];
    const rdx = dx / len, rdy = dy / len, rdz = dz / len;

    let bestT = Infinity;
    let bestPt = null;

    // 1. Exact Möller–Trumbore ray-triangle intersection against visible 3D model meshes
    if (v3d.model && v3d.showModel3d && Array.isArray(v3d.model.meshes)) {
      const boardSubVis = v3d.pcbLayerVis['__board_substrate__'] !== false;
      const EPS = 1e-7;
      for (let mi = 0; mi < v3d.model.meshes.length; mi++) {
        const m = v3d.model.meshes[mi];
        if (m.isBoard && !boardSubVis) continue;
        const pos = m.positions;
        if (!pos || pos.length < 9) continue;
        const bb = ensure3dMeshBbox(m);
        if (bb) {
          let tmin = -Infinity, tmax = Infinity;
          if (Math.abs(rdx) < 1e-9) { if (ox < bb[0] || ox > bb[3]) continue; }
          else {
            let t1 = (bb[0] - ox) / rdx, t2 = (bb[3] - ox) / rdx;
            if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
            if (t1 > tmin) tmin = t1; if (t2 < tmax) tmax = t2;
            if (tmin > tmax) continue;
          }
          if (Math.abs(rdy) < 1e-9) { if (oy < bb[1] || oy > bb[4]) continue; }
          else {
            let t1 = (bb[1] - oy) / rdy, t2 = (bb[4] - oy) / rdy;
            if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
            if (t1 > tmin) tmin = t1; if (t2 < tmax) tmax = t2;
            if (tmin > tmax) continue;
          }
          if (Math.abs(rdz) < 1e-9) { if (oz < bb[2] || oz > bb[5]) continue; }
          else {
            let t1 = (bb[2] - oz) / rdz, t2 = (bb[5] - oz) / rdz;
            if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
            if (t1 > tmin) tmin = t1; if (t2 < tmax) tmax = t2;
            if (tmin > tmax) continue;
          }
          if (tmax < 0 || tmin > bestT) continue;
        }
        const idx = m.indices;
        const triCount = idx ? Math.floor(idx.length / 3) : Math.floor(pos.length / 9);
        for (let ti = 0; ti < triCount; ti++) {
          const i0 = (idx ? idx[ti * 3] : ti * 3) * 3;
          const i1 = (idx ? idx[ti * 3 + 1] : ti * 3 + 1) * 3;
          const i2 = (idx ? idx[ti * 3 + 2] : ti * 3 + 2) * 3;
          const v0x = pos[i0], v0y = pos[i0 + 1], v0z = pos[i0 + 2];
          const e1x = pos[i1] - v0x, e1y = pos[i1 + 1] - v0y, e1z = pos[i1 + 2] - v0z;
          const e2x = pos[i2] - v0x, e2y = pos[i2 + 1] - v0y, e2z = pos[i2 + 2] - v0z;
          const hx = rdy * e2z - rdz * e2y;
          const hy = rdz * e2x - rdx * e2z;
          const hz = rdx * e2y - rdy * e2x;
          const a = e1x * hx + e1y * hy + e1z * hz;
          if (a > -EPS && a < EPS) continue;
          const f = 1.0 / a;
          const sx = ox - v0x, sy = oy - v0y, sz = oz - v0z;
          const u = f * (sx * hx + sy * hy + sz * hz);
          if (u < 0 || u > 1) continue;
          const qx = sy * e1z - sz * e1y;
          const qy = sz * e1x - sx * e1z;
          const qz = sx * e1y - sy * e1x;
          const v = f * (rdx * qx + rdy * qy + rdz * qz);
          if (v < 0 || u + v > 1) continue;
          const t = f * (e2x * qx + e2y * qy + e2z * qz);
          if (t > 1e-4 && t < bestT) {
            bestT = t;
            bestPt = { x: ox + rdx * t, y: oy + rdy * t, z: oz + rdz * t };
          }
        }
      }
    }

    // 2. Intersect simulated 3D PCB top & bottom board planes within board bbox
    const sc = v3d.pcbScene;
    if (sc && sc.boardBbox && Math.abs(rdz) > 1e-6) {
      const [bxmin, bymin, bxmax, bymax] = sc.boardBbox;
      const align = sc.align;
      for (const zPlane of [sc.zTop, sc.zBot]) {
        const t = (zPlane - oz) / rdz;
        if (t > 1e-4 && t < bestT) {
          const wx = ox + rdx * t;
          const wy = oy + rdy * t;
          const px = wx - align.offX;
          const py = (wy - align.offY) * align.yFlip;
          if (px >= bxmin - 0.5 && px <= bxmax + 0.5 && py >= bymin - 0.5 && py <= bymax + 0.5) {
            bestT = t;
            bestPt = { x: wx, y: wy, z: zPlane };
          }
        }
      }
    }

    if (bestPt) return bestPt;

    // 3. Fallback: intersect horizontal plane through p1.z (or board zTop / target z), or camera-facing plane
    const refPt = rulerState.v3d.p1 || {
      x: v3d.cur.tx,
      y: v3d.cur.ty,
      z: sc ? sc.zTop : v3d.cur.tz,
    };
    if (Math.abs(rdz) > 0.12) {
      const t = (refPt.z - oz) / rdz;
      if (t > 1e-4) return { x: ox + rdx * t, y: oy + rdy * t, z: refPt.z };
    }
    const camZ = qRotVec(v3d.cur.q, [0, 0, 1]);
    const denom = rdx * camZ[0] + rdy * camZ[1] + rdz * camZ[2];
    if (Math.abs(denom) > 1e-6) {
      const t = ((refPt.x - ox) * camZ[0] + (refPt.y - oy) * camZ[1] + (refPt.z - oz) * camZ[2]) / denom;
      if (t > 1e-4) return { x: ox + rdx * t, y: oy + rdy * t, z: oz + rdz * t };
    }
    return null;
  }

  function render3dRulerOverlay() {
    if (!view3dRulerCanvas || !view3dVp) return;
    const r = rulerState.v3d;
    const hasDrawableRuler = Boolean(r.active && r.p1 && v3d.lastViewProj);
    if (!hasDrawableRuler) {
      if (!v3d.rulerOverlayDirty) return;
      const ctx = view3dRulerCanvas.getContext('2d');
      if (ctx) {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.clearRect(0, 0, view3dRulerCanvas.width, view3dRulerCanvas.height);
      }
      v3d.rulerOverlayDirty = false;
      return;
    }

    const rect = getCached3dRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const pw = Math.round(w * dpr);
    const ph = Math.round(h * dpr);
    if (view3dRulerCanvas.width !== pw || view3dRulerCanvas.height !== ph) {
      view3dRulerCanvas.width = pw;
      view3dRulerCanvas.height = ph;
    }
    const ctx = view3dRulerCanvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    v3d.rulerOverlayDirty = false;

    const proj = (x, y, z) => project3dToScreen(x, y, z, w, h);
    if (r.p2) {
      const sP1 = proj(r.p1.x, r.p1.y, r.p1.z);
      const sP2 = proj(r.p2.x, r.p2.y, r.p2.z);
      const sC1 = proj(r.p2.x, r.p1.y, r.p1.z);
      const sC2 = proj(r.p2.x, r.p2.y, r.p1.z);
      if (!sP1 || !sP2) return;
      const dx = r.p2.x - r.p1.x;
      const dy = r.p2.y - r.p1.y;
      const dz = r.p2.z - r.p1.z;
      const dist = Math.hypot(dx, dy, dz);
      drawSolidWorksMeasurement(ctx, w, h, {
        sP1,
        sP2,
        distMm: dist,
        darkBg: isDarkCanvasContext('3d'),
        segments: [
          {
            tag: 'dX:',
            valMm: dx,
            lineColor: '#EF4444',
            badgeBg: '#DC2626',
            a: sP1,
            b: sC1 || sP1,
            mid: sC1 ? [(sP1[0] + sC1[0]) * 0.5, (sP1[1] + sC1[1]) * 0.5] : sP1,
          },
          {
            tag: 'dY:',
            valMm: dy,
            lineColor: '#22C55E',
            badgeBg: '#15803D',
            a: sC1 || sP1,
            b: sC2 || sP2,
            mid: (sC1 && sC2) ? [(sC1[0] + sC2[0]) * 0.5, (sC1[1] + sC2[1]) * 0.5] : (sC1 || sP2),
          },
          {
            tag: 'dZ:',
            valMm: dz,
            lineColor: '#3B82F6',
            badgeBg: '#1D4ED8',
            a: sC2 || sP2,
            b: sP2,
            mid: sC2 ? [(sC2[0] + sP2[0]) * 0.5, (sC2[1] + sP2[1]) * 0.5] : sP2,
          },
        ],
      });
      v3d.rulerOverlayDirty = true;
    } else if (r.hover) {
      const dx = r.hover.x - r.p1.x;
      const dy = r.hover.y - r.p1.y;
      const dz = r.hover.z - r.p1.z;
      const dist = Math.hypot(dx, dy, dz);
      const ux = dist > 1e-6 ? dx / dist : 1;
      const uy = dist > 1e-6 ? dy / dist : 0;
      const uz = dist > 1e-6 ? dz / dist : 0;
      drawGraduatedRuler(
        ctx,
        w,
        h,
        (mm) => proj(r.p1.x + ux * mm, r.p1.y + uy * mm, r.p1.z + uz * mm),
        dist,
        { dx, dy, dz },
        { is3d: true }
      );
      v3d.rulerOverlayDirty = true;
    } else {
      const sP1 = proj(r.p1.x, r.p1.y, r.p1.z);
      if (!sP1) return;
      ctx.save();
      ctx.beginPath();
      ctx.arc(sP1[0], sP1[1], 4.5, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(sP1[0], sP1[1], 3.2, 0, Math.PI * 2);
      ctx.fillStyle = '#111827';
      ctx.fill();
      ctx.restore();
      v3d.rulerOverlayDirty = true;
    }
  }

  function pick3dComponentAt(clientX, clientY) {
    if (!state.pcbFilter.footprints) return null;
    if (!v3d.model || !v3d.showModel3d || !v3d.model.components?.length || !v3d.lastInvViewProj || !view3dVp) return null;
    const rect = getCached3dRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const ndcX = ((clientX - rect.left) / rect.width) * 2 - 1;
    const ndcY = 1 - ((clientY - rect.top) / rect.height) * 2;
    const unproj = (x, y, z) => {
      const m = v3d.lastInvViewProj;
      const ox = m[0]*x + m[4]*y + m[8]*z + m[12];
      const oy = m[1]*x + m[5]*y + m[9]*z + m[13];
      const oz = m[2]*x + m[6]*y + m[10]*z + m[14];
      const ow = m[3]*x + m[7]*y + m[11]*z + m[15] || 1;
      return [ox / ow, oy / ow, oz / ow];
    };
    const pNear = unproj(ndcX, ndcY, -1);
    const pFar = unproj(ndcX, ndcY, 1);
    const ox = pNear[0], oy = pNear[1], oz = pNear[2];
    const dx = pFar[0] - ox, dy = pFar[1] - oy, dz = pFar[2] - oz;
    const len = Math.hypot(dx, dy, dz) || 1;
    const rdx = dx / len, rdy = dy / len, rdz = dz / len;

    let best = null, bestT = Infinity;
    const pad = 0.25;
    const comps = v3d.model.components;
    for (let i = 0; i < comps.length; i++) {
      const c = comps[i];
      const b = c.bbox;
      let tmin = -Infinity, tmax = Infinity;

      if (Math.abs(rdx) < 1e-9) {
        if (ox < b[0] - pad || ox > b[3] + pad) continue;
      } else {
        let t1 = (b[0] - pad - ox) / rdx;
        let t2 = (b[3] + pad - ox) / rdx;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        if (t1 > tmin) tmin = t1;
        if (t2 < tmax) tmax = t2;
        if (tmin > tmax) continue;
      }

      if (Math.abs(rdy) < 1e-9) {
        if (oy < b[1] - pad || oy > b[4] + pad) continue;
      } else {
        let t1 = (b[1] - pad - oy) / rdy;
        let t2 = (b[4] + pad - oy) / rdy;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        if (t1 > tmin) tmin = t1;
        if (t2 < tmax) tmax = t2;
        if (tmin > tmax) continue;
      }

      if (Math.abs(rdz) < 1e-9) {
        if (oz < b[2] - pad || oz > b[5] + pad) continue;
      } else {
        let t1 = (b[2] - pad - oz) / rdz;
        let t2 = (b[5] + pad - oz) / rdz;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        if (t1 > tmin) tmin = t1;
        if (t2 < tmax) tmax = t2;
        if (tmin > tmax) continue;
      }

      if (tmax >= 0) {
        const tHit = tmin >= 0 ? tmin : tmax;
        if (tHit < bestT) { bestT = tHit; best = c; }
      }
    }
    return best;
  }

  function pick3dPcbAt(clientX, clientY) {
    const sc = v3d.pcbScene;
    if (!sc || !CP_DATA?.pcb || !v3d.lastInvViewProj || !view3dVp) return null;
    const rect = getCached3dRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const ndcX = ((clientX - rect.left) / rect.width) * 2 - 1;
    const ndcY = 1 - ((clientY - rect.top) / rect.height) * 2;
    const unproj = (x, y, z) => {
      const m = v3d.lastInvViewProj;
      const ox = m[0]*x + m[4]*y + m[8]*z + m[12];
      const oy = m[1]*x + m[5]*y + m[9]*z + m[13];
      const oz = m[2]*x + m[6]*y + m[10]*z + m[14];
      const ow = m[3]*x + m[7]*y + m[11]*z + m[15] || 1;
      return [ox / ow, oy / ow, oz / ow];
    };
    const pNear = unproj(ndcX, ndcY, -1);
    const pFar = unproj(ndcX, ndcY, 1);
    const rdx = pFar[0] - pNear[0], rdy = pFar[1] - pNear[1], rdz = pFar[2] - pNear[2];
    if (Math.abs(rdz) < 1e-6) return null;

    const rz = qRotVec(v3d.cur.q, [0, 0, 1]);
    const viewingTop = rz[2] >= 0;
    const targetZ = viewingTop ? sc.zTop : sc.zBot;
    const t = (targetZ - pNear[2]) / rdz;
    if (t < 0) return null;
    const wx = pNear[0] + rdx * t;
    const wy = pNear[1] + rdy * t;
    const align = sc.align;
    const px = wx - align.offX;
    const py = (wy - align.offY) * align.yFlip;

    const [bxmin, bymin, bxmax, bymax] = sc.boardBbox;
    if (px < bxmin - 0.5 || px > bxmax + 0.5 || py < bymin - 0.5 || py > bymax + 0.5) return null;

    const mmPerPx = (v3d.cur.dist * 2 * Math.tan(18 * Math.PI / 180)) / Math.max(rect.height, 1);
    const tol = Math.max(0.18, Math.min(2.5, mmPerPx * 6));
    const nets = CP_DATA.pcb.nets || [];
    const layers = CP_DATA.pcb.layers || [];
    const prefRole = viewingTop ? 'top-copper' : 'bot-copper';
    const cuOrder = [
      ...layers.filter(l => get3dLayerRole(l) === prefRole && is3dLayerVis(l.name)),
      ...layers.filter(l => l.group === 'copper' && get3dLayerRole(l) !== prefRole && is3dLayerVis(l.name)),
    ];

    const checkPadInLayer = (lyr, wantVia, isDrill) => {
      const pads = lyr.pads;
      if (!pads || !pads.length) return null;
      const padSearch = tol * 0.4 + (lyr._maxPadR || 0.5);
      const [cx0, cy0, cx1, cy1] = getCellRange(px - padSearch, py - padSearch, px + padSearch, py + padSearch);
      const stampArr = lyr._padStamp;
      const sid = stampArr ? ++lyr._padStampId : 0;
      const testPad = (p) => {
        const isVia = isDrill || (p[7] === 1);
        if (wantVia ? !isVia : isVia) return null;
        const nidx = p[6];
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return null;
        const r = Math.max(p[3] || 0.2, p[4] || 0.2) * 0.5 + tol * 0.4;
        if (Math.hypot(px - p[0], py - p[1]) <= r) return p;
        return null;
      };
      if (lyr._padGrid && stampArr) {
        for (let cy = cy0; cy <= cy1; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = cx0; cx <= cx1; cx++) {
            const cell = lyr._padGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length; k++) {
              const idx = cell[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              const hit = testPad(pads[idx]);
              if (hit) return hit;
            }
          }
        }
        for (let k = 0; k < (lyr._largePads?.length || 0); k++) {
          const idx = lyr._largePads[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          const hit = testPad(pads[idx]);
          if (hit) return hit;
        }
      }
      return null;
    };

    // 1. Vias / Drills
    if (state.pcbFilter.vias) {
      for (const lyr of layers) {
        if (lyr.group !== 'drill' || !is3dLayerVis(lyr.name)) continue;
        const hp = checkPadInLayer(lyr, true, true);
        if (hp) return { type: 'net', id: nets[hp[6]], hitKind: 'Via', layerName: lyr.name, px, py };
      }
    }

    // 2. Pads / Pins on visible copper (preferring camera-facing side)
    if (state.pcbFilter.pads) {
      for (const lyr of cuOrder) {
        const hp = checkPadInLayer(lyr, false, false);
        if (hp) {
          const nidx = hp[6];
          const compHit = state.pcbFilter.footprints ? findComponentAt(px, py) : null;
          if (compHit) {
            let nearPin = null, bestPd = Math.max(Math.max(hp[3], hp[4]) * 0.8, 0.4);
            for (const cp of compHit.pins || []) {
              const pd = Math.hypot(cp.x - hp[0], cp.y - hp[1]);
              if (pd < bestPd) { bestPd = pd; nearPin = cp; }
            }
            if (nearPin) {
              return { type: 'pin', id: `${compHit.refdes}.${nearPin.pin}`, ref: compHit.refdes, pin: nearPin.pin, net: nets[nidx], hitKind: 'Pin', layerName: lyr.name, px, py };
            }
          }
          return { type: 'net', id: nets[nidx], hitKind: 'Pad', layerName: lyr.name, px, py };
        }
      }
    }

    // 3. Tracks on visible copper
    if (state.pcbFilter.tracks) {
      for (const lyr of cuOrder) {
        if (!lyr.lines || !lyr.lines.length) continue;
        const lineSearch = tol * 0.5 + (lyr._maxLineHalfW || 0.25);
        const [cx0, cy0, cx1, cy1] = getCellRange(px - lineSearch, py - lineSearch, px + lineSearch, py + lineSearch);
        const stampArr = lyr._lineStamp;
        const sid = stampArr ? ++lyr._lineStampId : 0;
        const checkSeg = (seg) => {
          const nidx = seg[5];
          if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return false;
          return pointToSegDist(px, py, seg[0], seg[1], seg[2], seg[3]) <= (seg[4] || 0.15) * 0.5 + tol * 0.5;
        };
        if (lyr._lineGrid && stampArr) {
          for (let cy = cy0; cy <= cy1; cy++) {
            const rowOff = cy * PCB_GRID_N;
            for (let cx = cx0; cx <= cx1; cx++) {
              const cell = lyr._lineGrid[rowOff + cx];
              if (!cell) continue;
              for (let k = 0; k < cell.length; k++) {
                const idx = cell[k];
                if (stampArr[idx] === sid) continue;
                stampArr[idx] = sid;
                if (checkSeg(lyr.lines[idx])) {
                  return { type: 'net', id: nets[lyr.lines[idx][5]], hitKind: 'Track', layerName: lyr.name, px, py };
                }
              }
            }
          }
        }
      }
    }

    // 4. Component footprints on bare PCB (preferring camera-facing side)
    if (state.pcbFilter.footprints) {
      const compHit = findComponentAt(px, py);
      if (compHit) {
        const compBot = String(compHit.side || '').toLowerCase().startsWith('b');
        if (compBot === !viewingTop || v3d.xrayActive) {
          return { type: 'comp', id: compHit.refdes, hitKind: 'Footprint', layerName: compBot ? 'Bottom' : 'Top', px, py };
        }
      }
    }

    // 5. Zones on camera-facing copper layer
    const faceCu = cuOrder[0];
    if (state.pcbFilter.zones && faceCu && faceCu.polys && faceCu.polys.length && faceCu._polyGrid && faceCu._polyStamp) {
      const [cx, cy] = getCellRange(px, py, px, py);
      const stampArr = faceCu._polyStamp;
      const sid = ++faceCu._polyStampId;
      const checkPoly = (poly) => {
        const nidx = poly.n;
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return false;
        const bb = poly._bbox;
        if (bb && (px < bb[0] || px > bb[2] || py < bb[1] || py > bb[3])) return false;
        let inside = false;
        for (const contour of poly.c || []) {
          if (contour.pts && contour.pts.length >= 3 && pointInPolygon(px, py, contour.pts)) {
            inside = contour.i === 1 ? !inside : false;
          }
        }
        return inside;
      };
      const cell = faceCu._polyGrid[cy * PCB_GRID_N + cx];
      if (cell) {
        for (let k = 0; k < cell.length; k++) {
          const idx = cell[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          if (checkPoly(faceCu.polys[idx])) {
            return { type: 'net', id: nets[faceCu.polys[idx].n], hitKind: 'Zone', layerName: faceCu.name, px, py };
          }
        }
      }
    }
    return null;
  }

  if (view3dVp) {
    let dragMode = null;
    let downX = 0, downY = 0, lastX = 0, lastY = 0, moved = false;
    const activePtrs = new Map();
    let pinchDist = 0, pinchMidX = 0, pinchMidY = 0;
    let hoverRafId = 0;
    let pendingHoverClientX = 0;
    let pendingHoverClientY = 0;
    const cancelHoverRaf = () => {
      if (hoverRafId) {
        cancelAnimationFrame(hoverRafId);
        hoverRafId = 0;
      }
    };

    // Prevent mobile Safari / Android Chrome page scroll & pull-to-refresh during 1-finger orbit and 2-finger pan/zoom
    view3dVp.addEventListener('touchstart', (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    view3dVp.addEventListener('touchmove', (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    view3dVp.addEventListener('contextmenu', (e) => e.preventDefault());
    view3dVp.addEventListener('pointerenter', () => refresh3dVpRect());
    view3dVp.addEventListener('pointerdown', (e) => {
      if (!has3dScene() || e.target.closest('#cp-3d-viewcube')) return;
      refresh3dVpRect();
      cancelHoverRaf();
      if (e.pointerType === 'touch' && e.cancelable) e.preventDefault();
      activePtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      view3dVp.setPointerCapture(e.pointerId);
      downX = lastX = e.clientX;
      downY = lastY = e.clientY;
      moved = false;
      if (activePtrs.size === 2) {
        const pts = Array.from(activePtrs.values());
        pinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        pinchMidX = (pts[0].x + pts[1].x) * 0.5;
        pinchMidY = (pts[0].y + pts[1].y) * 0.5;
        dragMode = 'pinch';
      } else if (e.pointerType === 'touch') {
        dragMode = v3d.spatialTool === 'pan' ? 'pan' : 'orbit';
      } else {
        const altDrag = (e.button === 2 || e.button === 1 || e.shiftKey);
        dragMode = v3d.spatialTool === 'pan'
          ? (altDrag ? 'orbit' : 'pan')
          : (altDrag ? 'pan' : 'orbit');
      }
    });

    view3dVp.addEventListener('pointermove', (e) => {
      if (!has3dScene()) return;
      if (e.pointerType === 'touch' && e.cancelable) e.preventDefault();
      if (activePtrs.has(e.pointerId)) {
        activePtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      }
      if (dragMode === 'pinch' && activePtrs.size === 2) {
        const pts = Array.from(activePtrs.values());
        const d = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        const midX = (pts[0].x + pts[1].x) * 0.5;
        const midY = (pts[0].y + pts[1].y) * 0.5;
        const mdx = midX - pinchMidX;
        const mdy = midY - pinchMidY;
        if (Math.abs(mdx) > 0.01 || Math.abs(mdy) > 0.01) {
          const rect = getCached3dRect();
          const scale = (v3d.tgt.dist * 0.72) / Math.max(rect.height, 1);
          const camRight = qRotVec(v3d.cur.q, [1, 0, 0]);
          const camUp = qRotVec(v3d.cur.q, [0, 1, 0]);
          v3d.tgt.tx += (-mdx * camRight[0] + mdy * camUp[0]) * scale;
          v3d.tgt.ty += (-mdx * camRight[1] + mdy * camUp[1]) * scale;
          v3d.tgt.tz += (-mdx * camRight[2] + mdy * camUp[2]) * scale;
          request3dRender();
        }
        if (pinchDist > 1 && d > 1) {
          v3d.tgt.dist = Math.max(v3d.radius * 0.12, Math.min(v3d.radius * 12, v3d.tgt.dist * (pinchDist / d)));
          request3dRender();
        }
        pinchDist = d;
        pinchMidX = midX;
        pinchMidY = midY;
        moved = true;
        return;
      }
      if (dragMode) {
        const dx = e.clientX - lastX;
        const dy = e.clientY - lastY;
        if (Math.hypot(e.clientX - downX, e.clientY - downY) > 4) moved = true;
        lastX = e.clientX;
        lastY = e.clientY;
        if (dragMode === 'orbit') {
          const camRight = qRotVec(v3d.tgt.q, [1, 0, 0]);
          const camUp = qRotVec(v3d.tgt.q, [0, 1, 0]);
          const dqY = qFromAxisAngle(camUp[0], camUp[1], camUp[2], -dx * 0.008);
          const dqX = qFromAxisAngle(camRight[0], camRight[1], camRight[2], -dy * 0.008);
          v3d.tgt.q = qNorm(qMul(dqY, qMul(dqX, v3d.tgt.q)));
          if (v3d.viewPreset !== 'free') {
            v3d.viewPreset = 'free';
            update3dModeButtons();
          }
          request3dRender();
        } else if (dragMode === 'pan') {
          const rect = getCached3dRect();
          const scale = (v3d.tgt.dist * 0.72) / Math.max(rect.height, 1);
          const camRight = qRotVec(v3d.cur.q, [1, 0, 0]);
          const camUp = qRotVec(v3d.cur.q, [0, 1, 0]);
          v3d.tgt.tx += (-dx * camRight[0] + dy * camUp[0]) * scale;
          v3d.tgt.ty += (-dx * camRight[1] + dy * camUp[1]) * scale;
          v3d.tgt.tz += (-dx * camRight[2] + dy * camUp[2]) * scale;
          request3dRender();
        }
        return;
      }
      pendingHoverClientX = e.clientX;
      pendingHoverClientY = e.clientY;
      if (!hoverRafId) {
        hoverRafId = requestAnimationFrame(() => {
          hoverRafId = 0;
          if (dragMode || activePtrs.size > 0 || !has3dScene()) return;
          if (rulerState.v3d.active) {
            if (v3d.hoverRef) { v3d.hoverRef = ''; request3dRender(); }
            v3d.hoverPcbHit = null;
            view3dVp.style.cursor = 'crosshair';
            if (view3dTip) view3dTip.style.display = 'none';
            if (rulerState.v3d.p1 && !rulerState.v3d.p2) {
              rulerState.v3d.hover = pick3dPointAt(pendingHoverClientX, pendingHoverClientY);
              render3dRulerOverlay();
            }
            return;
          }
          const hit = pick3dComponentAt(pendingHoverClientX, pendingHoverClientY);
          const pcbHit = hit ? null : pick3dPcbAt(pendingHoverClientX, pendingHoverClientY);
          const nextRef = hit ? hit.refdes : '';
          if (nextRef !== v3d.hoverRef) {
            v3d.hoverRef = nextRef;
            request3dRender();
          }
          v3d.hoverPcbHit = pcbHit;
          view3dVp.style.cursor = (nextRef || pcbHit) ? 'pointer' : 'grab';
          if (view3dTip) {
            if (hit) {
              const rect = getCached3dRect();
              view3dTip.textContent = `Component: ${hit.refdes}${hit.packageName ? ' (' + hit.packageName + ')' : ''}`;
              view3dTip.style.left = `${pendingHoverClientX - rect.left + 14}px`;
              view3dTip.style.top = `${pendingHoverClientY - rect.top + 14}px`;
              view3dTip.style.display = 'block';
            } else if (pcbHit) {
              const rect = getCached3dRect();
              let tipTxt = '';
              if (pcbHit.type === 'pin') tipTxt = `Pin ${pcbHit.id}${pcbHit.net ? ' · Net: ' + pcbHit.net : ''} (${pcbHit.layerName})`;
              else if (pcbHit.type === 'comp') tipTxt = `Footprint: ${pcbHit.id} (${pcbHit.layerName})`;
              else tipTxt = `${pcbHit.hitKind || 'Net'}: ${pcbHit.id} (${pcbHit.layerName})`;
              view3dTip.textContent = tipTxt;
              view3dTip.style.left = `${pendingHoverClientX - rect.left + 14}px`;
              view3dTip.style.top = `${pendingHoverClientY - rect.top + 14}px`;
              view3dTip.style.display = 'block';
            } else {
              view3dTip.style.display = 'none';
            }
          }
        });
      }
    });

    const endPtr = (e) => {
      activePtrs.delete(e.pointerId);
      try { view3dVp.releasePointerCapture(e.pointerId); } catch (_) {}
      if (!moved && (dragMode === 'orbit' || dragMode === 'pan')) {
        if (rulerState.v3d.active) {
          const pt = pick3dPointAt(e.clientX, e.clientY);
          if (pt) {
            if (!rulerState.v3d.p1 || rulerState.v3d.p2) {
              rulerState.v3d.p1 = pt;
              rulerState.v3d.p2 = null;
              rulerState.v3d.hover = pt;
            } else {
              rulerState.v3d.p2 = pt;
            }
            render3dRulerOverlay();
          }
          if (activePtrs.size === 0) dragMode = null;
          return;
        }
        const hit = pick3dComponentAt(e.clientX, e.clientY);
        if (hit) {
          selectEntity('comp', hit.refdes, { jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
        } else {
          const pcbHit = pick3dPcbAt(e.clientX, e.clientY);
          if (pcbHit) {
            if (pcbHit.type === 'pin') {
              selectEntity('pin', pcbHit.id, { ref: pcbHit.ref, pin: pcbHit.pin, net: pcbHit.net, hitKind: pcbHit.hitKind, jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
            } else if (pcbHit.type === 'comp') {
              selectEntity('comp', pcbHit.id, { hitKind: pcbHit.hitKind, jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
            } else {
              selectEntity('net', pcbHit.id, { hitKind: pcbHit.hitKind, jumpSchPage: true, multi: !!e.shiftKey, from3d: true });
            }
          } else if (!e.shiftKey) {
            clearSelection();
          }
        }
      }
      if (activePtrs.size === 0) dragMode = null;
    };
    view3dVp.addEventListener('pointerup', endPtr);
    view3dVp.addEventListener('pointercancel', endPtr);
    view3dVp.addEventListener('pointerleave', () => {
      cancelHoverRaf();
      if (v3d.hoverRef) { v3d.hoverRef = ''; request3dRender(); }
      v3d.hoverPcbHit = null;
      if (view3dTip) view3dTip.style.display = 'none';
      if (rulerState.v3d.active && rulerState.v3d.hover) {
        rulerState.v3d.hover = null;
        render3dRulerOverlay();
      }
    });
    view3dVp.addEventListener('dblclick', (e) => {
      if (e.target.closest('#cp-3d-viewcube')) return;
      fit3dCamera(false);
    });
    view3dVp.addEventListener('wheel', (e) => {
      if (!has3dScene()) return;
      e.preventDefault();
      const factor = Math.exp(Math.max(-120, Math.min(120, e.deltaY)) * 0.0014);
      v3d.tgt.dist = Math.max(v3d.radius * 0.12, Math.min(v3d.radius * 12, v3d.tgt.dist * factor));
      request3dRender();
    }, { passive: false });
  }

  if (view3dSeg) {
    view3dSeg.querySelectorAll('[data-3d-view]').forEach(btn => {
      btn.addEventListener('click', () => set3dViewPreset(btn.dataset['3dView']));
    });
  }
  if (view3dOrbitBtn) {
    view3dOrbitBtn.addEventListener('click', () => {
      v3d.spatialTool = 'orbit';
      update3dModeButtons();
    });
  }
  if (view3dPanBtn) {
    view3dPanBtn.addEventListener('click', () => {
      v3d.spatialTool = 'pan';
      update3dModeButtons();
    });
  }
  if (view3dRulerBtn) {
    view3dRulerBtn.addEventListener('click', () => toggleRuler('3d'));
  }
  if (view3dXrayBtn) {
    view3dXrayBtn.addEventListener('click', () => {
      v3d.xrayActive = !v3d.xrayActive;
      v3d.tgt.xray = v3d.xrayActive ? 1 : 0;
      update3dModeButtons();
      request3dRender();
    });
  }
  if (view3dZoomInBtn) {
    view3dZoomInBtn.addEventListener('click', () => {
      if (!has3dScene()) return;
      v3d.tgt.dist = Math.max(v3d.radius * 0.12, v3d.tgt.dist / 1.32);
      request3dRender();
    });
  }
  if (view3dZoomOutBtn) {
    view3dZoomOutBtn.addEventListener('click', () => {
      if (!has3dScene()) return;
      v3d.tgt.dist = Math.min(v3d.radius * 12, v3d.tgt.dist * 1.32);
      request3dRender();
    });
  }
  if (view3dFitBtn) {
    view3dFitBtn.addEventListener('click', () => fit3dCamera(false));
  }
  function toggle3dSidebar(show) {
    if (!view3dSidebar || !view3dPanelToggle) return;
    const vis = typeof show === 'boolean' ? show : view3dSidebar.classList.contains('collapsed');
    view3dSidebar.classList.toggle('collapsed', !vis);
    if (view3dSbResizer) view3dSbResizer.hidden = !vis;
    syncPanelToggleIcon(view3dPanelToggle, view3dSidebar);
    schedulePanelResize();
  }
  if (view3dSidebar) {
    view3dSidebar.addEventListener('transitionend', e => {
      if (e.target === view3dSidebar && e.propertyName === 'width') resize3dCanvas();
    });
  }
  if (view3dPanelToggle) view3dPanelToggle.addEventListener('click', () => toggle3dSidebar());
  if (view3dSbClose) view3dSbClose.addEventListener('click', () => toggle3dSidebar(false));

  // ── 3D VIEWCUBE (TOP-RIGHT INTERACTIVE NAVIGATION WIDGET) ─────────────
  const VC_SPLIT = 0.56;
  const vcState = {
    ready: false,
    compassRing: null,
    compassLabels: [],
    sideItems: [],
    facetItems: [],
    wirePath: null,
  };

  function init3dViewCube() {
    if (!view3dVcSvg || vcState.ready) return;
    const SVG_NS = 'http://www.w3.org/2000/svg';
    const mk = (tag, attrs) => {
      const el = document.createElementNS(SVG_NS, tag);
      if (attrs) {
        for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
      }
      return el;
    };

    const compassG = mk('g', { 'aria-hidden': 'true' });
    vcState.compassRing = mk('path', { class: 'cp-vc-compass-ring', 'fill-rule': 'evenodd' });
    compassG.appendChild(vcState.compassRing);
    for (const card of [
      { txt: 'N', x: 0, y: 1 },
      { txt: 'E', x: 1, y: 0 },
      { txt: 'S', x: 0, y: -1 },
      { txt: 'W', x: -1, y: 0 },
    ]) {
      const t = mk('text', {
        class: 'cp-vc-compass-lbl',
        'text-anchor': 'middle',
        'dominant-baseline': 'central',
      });
      t.textContent = card.txt;
      compassG.appendChild(t);
      vcState.compassLabels.push({ el: t, x: card.x, y: card.y });
    }
    view3dVcSvg.appendChild(compassG);

    const cubeG = mk('g');
    const C = VC_SPLIT;
    const sideUvPts = [
      [-C, -C], [C, -C], [C, C], [-C, C],
    ];
    const sideById = Object.create(null);

    for (const s of V3D_VIEWCUBE_SIDES) {
      const g = mk('g', {
        class: 'cp-vc-btn cp-vc-side',
        'data-vc-id': s.id,
        'data-vc-title': `${s.title} view`,
        role: 'button',
        tabindex: '0',
        'aria-label': `${s.title} view`,
      });
      const poly = mk('polygon', { class: 'cp-vc-poly' });
      const txt = mk('text', {
        class: 'cp-vc-txt',
        x: 0,
        y: 0,
        'text-anchor': 'middle',
        'dominant-baseline': 'central',
        'font-size': s.label.length >= 6 ? '7.4' : s.label.length >= 5 ? '8.2' : '9.2',
      });
      txt.textContent = s.label;
      g.appendChild(poly);
      g.appendChild(txt);
      cubeG.appendChild(g);
      const pts3d = sideUvPts.map(([u, v]) => [
        s.normal[0] + u * s.uAxis[0] + v * s.vAxis[0],
        s.normal[1] + u * s.uAxis[1] + v * s.vAxis[1],
        s.normal[2] + u * s.uAxis[2] + v * s.vAxis[2],
      ]);
      const item = { def: s, g, poly, txt, pts3d, visible: false };
      vcState.sideItems.push(item);
      sideById[s.id] = item;
    }

    const addFacetGroup = (def, clsName, roleSuffix, tier) => {
      const g = mk('g', {
        class: `cp-vc-btn ${clsName}`,
        'data-vc-id': def.id,
        'data-vc-title': def.title,
        role: 'button',
        tabindex: '0',
        'aria-label': `${def.title} ${roleSuffix}`,
      });
      const facets = [];
      for (const s of V3D_VIEWCUBE_SIDES) {
        const dotN = s.normal[0] * def.dir[0] + s.normal[1] * def.dir[1] + s.normal[2] * def.dir[2];
        if (dotN <= 0) continue;
        const su = s.uAxis[0] * def.dir[0] + s.uAxis[1] * def.dir[1] + s.uAxis[2] * def.dir[2];
        const sv = s.vAxis[0] * def.dir[0] + s.vAxis[1] * def.dir[1] + s.vAxis[2] * def.dir[2];
        const u0 = su === 0 ? -C : (su > 0 ? C : -1);
        const u1 = su === 0 ? C : (su > 0 ? 1 : -C);
        const v0 = sv === 0 ? -C : (sv > 0 ? C : -1);
        const v1 = sv === 0 ? C : (sv > 0 ? 1 : -C);
        const pts3d = [
          [u0, v0], [u1, v0], [u1, v1], [u0, v1],
        ].map(([u, v]) => [
          s.normal[0] + u * s.uAxis[0] + v * s.vAxis[0],
          s.normal[1] + u * s.uAxis[1] + v * s.vAxis[1],
          s.normal[2] + u * s.uAxis[2] + v * s.vAxis[2],
        ]);
        const poly = mk('polygon', { class: 'cp-vc-poly' });
        g.appendChild(poly);
        facets.push({ side: sideById[s.id], poly, pts3d });
      }
      cubeG.appendChild(g);
      vcState.facetItems.push({ def, g, facets, tier });
    };

    for (const r of V3D_VIEWCUBE_RIDGES) addFacetGroup(r, 'cp-vc-ridge', 'ridge view', 1);
    for (const c of V3D_VIEWCUBE_CORNERS) addFacetGroup(c, 'cp-vc-corner', 'corner view', 2);

    vcState.wirePath = mk('path', { class: 'cp-vc-wire', 'aria-hidden': 'true' });
    cubeG.appendChild(vcState.wirePath);
    view3dVcSvg.appendChild(cubeG);

    const showTip = (btn) => {
      if (!view3dVcTip) return;
      const title = btn?.getAttribute('data-vc-title') || '';
      if (title) {
        view3dVcTip.textContent = title;
        view3dVcTip.classList.add('visible');
      } else {
        view3dVcTip.classList.remove('visible');
      }
    };

    let vcPtrId = null;
    let vcDownX = 0, vcDownY = 0, vcLastX = 0, vcLastY = 0, vcMoved = false;
    let vcDownBtn = null;

    view3dVcSvg.addEventListener('touchstart', (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    view3dVcSvg.addEventListener('touchmove', (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    view3dVcSvg.addEventListener('dblclick', (e) => e.stopPropagation());
    view3dVcSvg.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      if (e.button === 2) return;
      if (e.pointerType === 'touch' && e.cancelable) e.preventDefault();
      vcPtrId = e.pointerId;
      vcDownX = vcLastX = e.clientX;
      vcDownY = vcLastY = e.clientY;
      vcMoved = false;
      vcDownBtn = e.target.closest('.cp-vc-btn');
      try { view3dVcSvg.setPointerCapture(e.pointerId); } catch (_) {}
    });
    view3dVcSvg.addEventListener('pointermove', (e) => {
      if (vcPtrId !== e.pointerId) return;
      e.stopPropagation();
      const dx = e.clientX - vcLastX;
      const dy = e.clientY - vcLastY;
      if (!vcMoved && Math.hypot(e.clientX - vcDownX, e.clientY - vcDownY) > 4) {
        vcMoved = true;
        view3dVcSvg.classList.add('dragging');
        showTip(null);
      }
      vcLastX = e.clientX;
      vcLastY = e.clientY;
      if (vcMoved) {
        const camRight = qRotVec(v3d.tgt.q, [1, 0, 0]);
        const camUp = qRotVec(v3d.tgt.q, [0, 1, 0]);
        const dqY = qFromAxisAngle(camUp[0], camUp[1], camUp[2], -dx * 0.012);
        const dqX = qFromAxisAngle(camRight[0], camRight[1], camRight[2], -dy * 0.012);
        v3d.tgt.q = qNorm(qMul(dqY, qMul(dqX, v3d.tgt.q)));
        if (v3d.viewPreset !== 'free') {
          v3d.viewPreset = 'free';
          update3dModeButtons();
        }
        request3dRender();
      }
    });
    const endVcPtr = (e) => {
      if (vcPtrId !== e.pointerId) return;
      e.stopPropagation();
      try { view3dVcSvg.releasePointerCapture(e.pointerId); } catch (_) {}
      view3dVcSvg.classList.remove('dragging');
      const wasMoved = vcMoved;
      const btn = vcDownBtn;
      vcPtrId = null;
      vcMoved = false;
      vcDownBtn = null;
      if (!wasMoved && btn) {
        const id = btn.getAttribute('data-vc-id');
        if (id) set3dViewCubeTarget(id);
      }
    };
    view3dVcSvg.addEventListener('pointerup', endVcPtr);
    view3dVcSvg.addEventListener('pointercancel', endVcPtr);
    view3dVcSvg.addEventListener('pointerover', (e) => {
      if (vcPtrId !== null && vcMoved) return;
      showTip(e.target.closest('.cp-vc-btn'));
    });
    view3dVcSvg.addEventListener('pointerout', (e) => {
      const next = e.relatedTarget ? e.relatedTarget.closest?.('.cp-vc-btn') : null;
      if (!next) showTip(null);
    });
    view3dVcSvg.addEventListener('focusin', (e) => showTip(e.target.closest('.cp-vc-btn')));
    view3dVcSvg.addEventListener('focusout', () => showTip(null));
    view3dVcSvg.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      const btn = e.target.closest('.cp-vc-btn');
      if (!btn) return;
      e.preventDefault();
      e.stopPropagation();
      const id = btn.getAttribute('data-vc-id');
      if (id) set3dViewCubeTarget(id);
    });

    if (view3dVcHome) {
      view3dVcHome.addEventListener('pointerdown', (e) => e.stopPropagation());
      view3dVcHome.addEventListener('dblclick', (e) => e.stopPropagation());
      view3dVcHome.addEventListener('click', (e) => {
        e.stopPropagation();
        if (has3dScene()) {
          set3dViewPreset('top', true);
        } else {
          v3d.viewPreset = 'top';
          v3d.tgt.q = Q_TOP.slice();
          update3dModeButtons();
          request3dRender();
        }
      });
    }
    if (view3dVcIso) {
      view3dVcIso.addEventListener('pointerdown', (e) => e.stopPropagation());
      view3dVcIso.addEventListener('dblclick', (e) => e.stopPropagation());
      view3dVcIso.addEventListener('click', (e) => {
        e.stopPropagation();
        toggle3dIsoMode();
      });
    }
    vcState.ready = true;
  }

  function update3dViewCube() {
    if (!view3dVcSvg) return;
    if (!vcState.ready) init3dViewCube();
    if (!vcState.ready) return;

    const q = v3d.cur.q;
    const ob = v3d.cur.ortho;
    const rx = qRotVec(q, [1, 0, 0]);
    const ry = qRotVec(q, [0, 1, 0]);
    const rz = qRotVec(q, [0, 0, 1]);
    const D = 6.2;
    const R = 30;
    const proj = (x, y, z) => {
      const cx = x * rx[0] + y * rx[1] + z * rx[2];
      const cy = x * ry[0] + y * ry[1] + z * ry[2];
      const cz = x * rz[0] + y * rz[1] + z * rz[2];
      const persp = D / Math.max(1.2, D - cz);
      const s = persp * (1 - ob) + ob;
      return [cx * s * R, -cy * s * R];
    };
    const ptsStr = (pts) => pts.map((p) => {
      const xy = proj(p[0], p[1], p[2]);
      return `${xy[0].toFixed(2)},${xy[1].toFixed(2)}`;
    }).join(' ');

    const theme = document.documentElement.getAttribute('data-theme');
    const shadeColor = (light, tier) => {
      const t = Math.max(0, Math.min(1, light));
      let c0, c1;
      if (theme === 'light') {
        if (tier === 2) { c0 = [180, 190, 206]; c1 = [220, 228, 240]; }
        else if (tier === 1) { c0 = [191, 200, 214]; c1 = [232, 238, 246]; }
        else { c0 = [204, 212, 224]; c1 = [246, 249, 253]; }
      } else if (theme === 'papal') {
        if (tier === 2) { c0 = [214, 186, 106]; c1 = [247, 228, 162]; }
        else if (tier === 1) { c0 = [224, 200, 130]; c1 = [251, 239, 194]; }
        else { c0 = [236, 216, 156]; c1 = [255, 250, 226]; }
      } else {
        if (tier === 2) { c0 = [64, 72, 86]; c1 = [112, 122, 138]; }
        else if (tier === 1) { c0 = [57, 64, 76]; c1 = [102, 110, 126]; }
        else { c0 = [49, 55, 65]; c1 = [90, 98, 112]; }
      }
      const r = Math.round(c0[0] + (c1[0] - c0[0]) * t);
      const g = Math.round(c0[1] + (c1[1] - c0[1]) * t);
      const b = Math.round(c0[2] + (c1[2] - c0[2]) * t);
      return `rgb(${r},${g},${b})`;
    };

    // Compass ring at z = -1.14
    const ringZ = -1.14;
    const rOuter = 1.62;
    const rInner = 1.24;
    const segs = 36;
    let ringD = '';
    for (let i = 0; i < segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      const xy = proj(Math.cos(a) * rOuter, Math.sin(a) * rOuter, ringZ);
      ringD += (i === 0 ? 'M' : 'L') + xy[0].toFixed(2) + ' ' + xy[1].toFixed(2);
    }
    ringD += 'ZM';
    for (let i = segs - 1; i >= 0; i--) {
      const a = (i / segs) * Math.PI * 2;
      const xy = proj(Math.cos(a) * rInner, Math.sin(a) * rInner, ringZ);
      ringD += (i === segs - 1 ? '' : 'L') + xy[0].toFixed(2) + ' ' + xy[1].toFixed(2);
    }
    ringD += 'Z';
    vcState.compassRing.setAttribute('d', ringD);
    const ringVis = Math.min(1, Math.max(0.18, Math.abs(rz[2]) * 1.45 + 0.15));
    vcState.compassRing.style.opacity = ringVis.toFixed(2);
    const rLbl = (rOuter + rInner) * 0.5;
    for (const c of vcState.compassLabels) {
      const xy = proj(c.x * rLbl, c.y * rLbl, ringZ);
      c.el.setAttribute('x', xy[0].toFixed(2));
      c.el.setAttribute('y', xy[1].toFixed(2));
      c.el.style.opacity = Math.min(1, Math.max(0.25, Math.abs(rz[2]) * 1.6 + 0.2)).toFixed(2);
    }

    const minDot = (1 - ob) * (1 / D) + 0.004;
    const C = VC_SPLIT;
    let wireD = '';

    for (const item of vcState.sideItems) {
      const s = item.def;
      const n = s.normal;
      const nz = n[0] * rz[0] + n[1] * rz[1] + n[2] * rz[2];
      const vis = nz > minDot;
      item.visible = vis;
      if (!vis) {
        item.g.style.display = 'none';
        item.g.classList.remove('active');
        continue;
      }
      item.g.style.display = '';
      const ny = n[0] * ry[0] + n[1] * ry[1] + n[2] * ry[2];
      const light = 0.25 + 0.55 * Math.max(0, nz) + 0.20 * (ny * 0.5 + 0.5);
      item.light = light;
      item.poly.setAttribute('points', ptsStr(item.pts3d));
      item.poly.setAttribute('fill', shadeColor(light, 0));

      const qDot = Math.abs(q[0] * s.q[0] + q[1] * s.q[1] + q[2] * s.q[2] + q[3] * s.q[3]);
      item.g.classList.toggle('active', qDot > 0.9992);

      // Face label affine projection
      const ts = 0.032;
      const pC = proj(n[0], n[1], n[2]);
      const pU = proj(n[0] + s.uAxis[0] * ts, n[1] + s.uAxis[1] * ts, n[2] + s.uAxis[2] * ts);
      const pV = proj(n[0] - s.vAxis[0] * ts, n[1] - s.vAxis[1] * ts, n[2] - s.vAxis[2] * ts);
      const ma = (pU[0] - pC[0]).toFixed(4);
      const mb = (pU[1] - pC[1]).toFixed(4);
      const mc = (pV[0] - pC[0]).toFixed(4);
      const md = (pV[1] - pC[1]).toFixed(4);
      item.txt.setAttribute('transform', `matrix(${ma},${mb},${mc},${md},${pC[0].toFixed(2)},${pC[1].toFixed(2)})`);
      item.txt.style.opacity = nz < 0.22 ? Math.max(0, (nz - 0.06) / 0.16).toFixed(2) : '1';

      // Outer border + 3x3 grid lines separating side, ridges, and corners
      const pt = (u, v) => [
        n[0] + u * s.uAxis[0] + v * s.vAxis[0],
        n[1] + u * s.uAxis[1] + v * s.vAxis[1],
        n[2] + u * s.uAxis[2] + v * s.vAxis[2],
      ];
      const addSeg = (u0, v0, u1, v1) => {
        const pa = proj(...pt(u0, v0));
        const pb = proj(...pt(u1, v1));
        wireD += `M${pa[0].toFixed(2)} ${pa[1].toFixed(2)}L${pb[0].toFixed(2)} ${pb[1].toFixed(2)}`;
      };
      const o0 = proj(...pt(-1, -1)), o1 = proj(...pt(1, -1)), o2 = proj(...pt(1, 1)), o3 = proj(...pt(-1, 1));
      wireD += `M${o0[0].toFixed(2)} ${o0[1].toFixed(2)}L${o1[0].toFixed(2)} ${o1[1].toFixed(2)}L${o2[0].toFixed(2)} ${o2[1].toFixed(2)}L${o3[0].toFixed(2)} ${o3[1].toFixed(2)}Z`;
      addSeg(-1, -C, 1, -C);
      addSeg(-1, C, 1, C);
      addSeg(-C, -1, -C, 1);
      addSeg(C, -1, C, 1);
    }

    for (const fItem of vcState.facetItems) {
      let anyVis = false;
      for (const f of fItem.facets) {
        if (f.side.visible) {
          anyVis = true;
          f.poly.style.display = '';
          f.poly.setAttribute('points', ptsStr(f.pts3d));
          f.poly.setAttribute('fill', shadeColor(f.side.light, fItem.tier));
        } else {
          f.poly.style.display = 'none';
        }
      }
      fItem.g.style.display = anyVis ? '' : 'none';
      const fq = fItem.def.q;
      const fDot = Math.abs(q[0] * fq[0] + q[1] * fq[1] + q[2] * fq[2] + q[3] * fq[3]);
      fItem.g.classList.toggle('active', anyVis && fDot > 0.9992);
    }

    vcState.wirePath.setAttribute('d', wireD);
  }

  init3dViewCube();
  update3dViewCube();
  upload3dModel(null);

  const AR_PAUSE_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';
  const AR_PLAY_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>';
  const AR_FLASHLIGHT_ON_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 2h12v3H6V2zm0 5v1l2 3v11h8V11l2-3V7H6zm6 8.5c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5z"/></svg>';
  const AR_FLASHLIGHT_OFF_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M18 5V2H6v1.17L7.83 5H18zm-2 6 2-3V7H9.83L16 13.17V11zM2.81 2.81 1.39 4.22 8 10.83V22h8v-3.17l3.78 3.78 1.41-1.41L2.81 2.81z"/></svg>';

  const arStatusBadge = document.getElementById('cp-ar-status');
  const arFreezeBtn = document.getElementById('cp-ar-freeze');
  const arTorchBtn = document.getElementById('cp-ar-torch');
  const arSetupBtn = document.getElementById('cp-ar-setup');
  const arRulerBtn = document.getElementById('cp-ar-ruler');
  const arZoomInBtn = document.getElementById('cp-ar-zoom-in');
  const arZoomOutBtn = document.getElementById('cp-ar-zoom-out');
  const arFitBtn = document.getElementById('cp-ar-fit');
  const arPanelToggle = document.getElementById('cp-ar-panel-toggle');
  const arSidebar = document.getElementById('cp-ar-sidebar');
  const arSbClose = document.getElementById('cp-ar-sb-close');
  const arVideo = document.getElementById('cp-ar-video');
  const arCanvas = document.getElementById('cp-ar-canvas');
  const arTooltip = document.getElementById('cp-ar-tooltip');
  const arWatermark = document.getElementById('cp-ar-watermark');
  const arHud = document.getElementById('cp-ar-hud');
  const arHudMarkers = document.getElementById('cp-ar-hud-markers');
  const arHudSide = document.getElementById('cp-ar-hud-side');
  const arHudAlign = document.getElementById('cp-ar-hud-align');
  const arAlignBanner = document.getElementById('cp-ar-align-banner');
  const arAlignPrompt = document.getElementById('cp-ar-align-prompt');
  const arAlignConfirm = document.getElementById('cp-ar-align-confirm');
  const arAlignCancel = document.getElementById('cp-ar-align-cancel');
  const arPermCard = document.getElementById('cp-ar-perm-card');
  const arPermTitle = document.getElementById('cp-ar-perm-title');
  const arPermSummary = document.getElementById('cp-ar-perm-summary');
  const arPermSteps = document.getElementById('cp-ar-perm-steps');
  const arPermNote = document.getElementById('cp-ar-perm-note');
  const arPermClose = document.getElementById('cp-ar-perm-close');
  const arPermRetry = document.getElementById('cp-ar-perm-retry');
  const arPermCopyUrl = document.getElementById('cp-ar-perm-copy-url');
  const arPermReload = document.getElementById('cp-ar-perm-reload');
  const arFooterStatus = document.getElementById('cp-ar-footer-status');

  const arSbCalib = document.getElementById('ar-sb-calib');
  const arSbMarkers = document.getElementById('ar-sb-markers');
  const arSbDetectedSide = document.getElementById('ar-sb-detected-side');
  const arSideSeg = document.getElementById('ar-side-seg');
  const arBtnAlign2 = document.getElementById('ar-btn-align-2');
  const arBtnAlign4 = document.getElementById('ar-btn-align-4');
  const arBtnAlignShape = document.getElementById('ar-btn-align-shape');
  const arBtnRecheckSide = document.getElementById('ar-btn-recheck-side');
  const arBtnAlignReset = document.getElementById('ar-btn-align-reset');
  const arOptFollow = document.getElementById('ar-opt-follow');
  const arBotStartIdInput = document.getElementById('ar-bot-start-id');
  const arOptMarkers = document.getElementById('ar-opt-markers');
  const arOptOutline = document.getElementById('ar-opt-outline');
  const arOptCurrentSideOnly = document.getElementById('ar-opt-current-side-only');
  const arOptOpacity = document.getElementById('ar-opt-opacity');

  const arSetupModal = document.getElementById('gem-ar-setup-modal');
  const arSetupClose = document.getElementById('gem-ar-setup-x');
  const arSecCalib = document.getElementById('ar-sec-calib');
  const arSetupCamSelect = document.getElementById('ar-setup-cam-select');
  const arSetupCamRefresh = document.getElementById('ar-setup-cam-refresh');
  const arSetupPreviewHint = document.getElementById('ar-setup-preview-hint');
  const arCalibExplain = document.getElementById('ar-calib-explain');
  const arCalibStatus = document.getElementById('ar-calib-status');
  const arCalibCount = document.getElementById('ar-calib-count');
  const arCalibCaptureBtn = document.getElementById('ar-calib-capture');
  const arCalibComputeBtn = document.getElementById('ar-calib-compute');
  const arCalibClearBtn = document.getElementById('ar-calib-clear-samples');
  const arCalibResetSavedBtn = document.getElementById('ar-calib-reset-saved');

  const arGenType = document.getElementById('ar-gen-type');
  const arGenResetDefaults = document.getElementById('ar-gen-reset-defaults');
  const arGenCols = document.getElementById('ar-gen-cols');
  const arGenRows = document.getElementById('ar-gen-rows');
  const arGenSquareRow = document.getElementById('ar-gen-square-row');
  const arGenSquare = document.getElementById('ar-gen-square');
  const arGenMarker = document.getElementById('ar-gen-marker');
  const arGenSepRow = document.getElementById('ar-gen-sep-row');
  const arGenSep = document.getElementById('ar-gen-sep');
  const arGenDict = document.getElementById('ar-gen-dict');
  const arGenStartId = document.getElementById('ar-gen-startid');
  const arGenMargin = document.getElementById('ar-gen-margin');
  const arGenPage = document.getElementById('ar-gen-page');
  const arGenBorder = document.getElementById('ar-gen-border');
  const arGenExtrasGroup = document.getElementById('ar-gen-extras-group');
  const arGenIdPt = document.getElementById('ar-gen-idpt');
  const arGenCutMarks = document.getElementById('ar-gen-cutmarks');
  const arGenPreviewModeSeg = document.getElementById('ar-gen-preview-mode');
  const arGenSavePdfBtn = document.getElementById('ar-gen-save-pdf');
  const arGenStage = document.getElementById('ar-gen-stage');
  const arGenCanvas = document.getElementById('ar-gen-canvas');
  const arGenDims = document.getElementById('ar-gen-dims');
  const arGenStatus = document.getElementById('ar-gen-status');

  const AR_LS_CAM_KEY = 'xprobe_ar_camera_id_v1';
  const AR_LS_CALIB_PREFIX = 'xprobe_ar_calib_v1_';
  const AR_LS_ARUCO_CFG = 'xprobe_ar_cfg_aruco_v1';
  const AR_LS_CHARUCO_CFG = 'xprobe_ar_cfg_charuco_v1';
  const AR_LS_ALIGN_PREFIX = 'xprobe_ar_align_v1_';
  const AR_STORAGE_ENVELOPE_VERSION = 1;
  const AR_CAM_TTL_MS = 30 * 24 * 60 * 60 * 1000;   // 30 days
  const AR_CFG_TTL_MS = 90 * 24 * 60 * 60 * 1000;   // 90 days
  const AR_CALIB_TTL_MS = 90 * 24 * 60 * 60 * 1000; // 90 days

  const arState = {
    mounted: false,
    selectionUiDirty: false,
    running: false,
    sessionToken: 0,
    torchOn: false,
    stream: null,
    rafId: 0,
    rvfcId: 0,
    lastVideoTime: -1,
    canvasW: 0,
    canvasH: 0,
    calibCache: new Map(),
    zoom: 1,
    panX: 0,
    panY: 0,
    dragging: false,
    dragMoved: false,
    dragStartX: 0,
    dragStartY: 0,
    dragPanX: 0,
    dragPanY: 0,
    selectedDeviceId: '',
    fpsFrames: 0,
    fpsLastTs: 0,
    fpsVal: 0,
    frameCounter: 0,
    sideMode: 'auto', // 'auto' | 'top' | 'bottom'
    detectedSide: 'top',
    sideVotesTop: 0,
    sideVotesBot: 0,
    sideConfidence: 0,
    lastMarkers: [],
    lastHMatToImg: null,
    lastHImgToMat: null,
    lastHImgToCanvas: null,
    lastHPcbToCanvas: null,
    alignData: { top: null, bottom: null }, // H_pcbToMat per side
    alignWizard: null, // { mode: 2|4|'shape'|'bbox'|'auto', ... }
    pcbTracker: null,
    lastFollowSaveTs: 0,
    lastHoverAr: null,
    refTopImgData: null,
    refBotImgData: null,
    refBoardKey: '',
    arucoCfg: null,
    charucoCfg: null,
    genBoardType: 'aruco',
    genPreviewMode: 'fit',
    calibSamples: [],
    lastCharucoDet: null,
    procCanvas: document.createElement('canvas'),
    engineLoaded: false,
    enginePromise: null,
    cv: null,
    lastDiscreteStatus: '',
    lastCharucoState: '',
    lastGenHadWarn: false,
  };

  function arTtlSet(key, value, ttlMs) {
    try {
      const env = {
        v: AR_STORAGE_ENVELOPE_VERSION,
        value,
        expiresAt: Date.now() + ttlMs,
      };
      localStorage.setItem(key, JSON.stringify(env));
    } catch (_) {}
  }

  function arSetSavedCameraId(deviceId) {
    try {
      if (!deviceId || typeof deviceId !== 'string') {
        localStorage.removeItem(AR_LS_CAM_KEY);
      } else {
        arTtlSet(AR_LS_CAM_KEY, deviceId, AR_CAM_TTL_MS);
      }
    } catch (_) {}
  }

  function arGetSavedCameraId() {
    try {
      const raw = localStorage.getItem(AR_LS_CAM_KEY);
      if (raw === null) return '';
      const trimmed = raw.trim();
      if (!trimmed) {
        localStorage.removeItem(AR_LS_CAM_KEY);
        return '';
      }
      if (trimmed.startsWith('{') || trimmed.startsWith('[') || trimmed === 'null' || trimmed === 'true' || trimmed === 'false') {
        let parsed;
        try { parsed = JSON.parse(raw); } catch (_) {
          localStorage.removeItem(AR_LS_CAM_KEY);
          return '';
        }
        if (
          parsed && typeof parsed === 'object' && !Array.isArray(parsed) &&
          parsed.v === AR_STORAGE_ENVELOPE_VERSION &&
          typeof parsed.expiresAt === 'number' && Number.isFinite(parsed.expiresAt) &&
          parsed.expiresAt > Date.now() &&
          typeof parsed.value === 'string' && parsed.value.trim().length > 0
        ) {
          return parsed.value;
        }
        localStorage.removeItem(AR_LS_CAM_KEY);
        return '';
      }
      // Migrate legacy un-enveloped camera deviceId string to a bounded TTL envelope.
      arTtlSet(AR_LS_CAM_KEY, raw, AR_CAM_TTL_MS);
      return raw;
    } catch (_) {
      return '';
    }
  }

  function arTtlGetObject(key, ttlMs) {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) return null;
      let parsed;
      try { parsed = JSON.parse(raw); } catch (_) {
        localStorage.removeItem(key);
        return null;
      }
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        localStorage.removeItem(key);
        return null;
      }
      const hasEnvelopeFields =
        Object.prototype.hasOwnProperty.call(parsed, 'v') ||
        Object.prototype.hasOwnProperty.call(parsed, 'expiresAt');
      if (hasEnvelopeFields) {
        if (
          parsed.v === AR_STORAGE_ENVELOPE_VERSION &&
          typeof parsed.expiresAt === 'number' && Number.isFinite(parsed.expiresAt) &&
          parsed.expiresAt > Date.now() &&
          parsed.value && typeof parsed.value === 'object' && !Array.isArray(parsed.value)
        ) {
          return parsed.value;
        }
        localStorage.removeItem(key);
        return null;
      }
      // Migrate valid legacy un-enveloped object record to a bounded TTL envelope.
      if (Object.keys(parsed).length === 0) {
        localStorage.removeItem(key);
        return null;
      }
      arTtlSet(key, parsed, ttlMs);
      return parsed;
    } catch (_) {
      return null;
    }
  }

  function arPruneExpiredStorage() {
    try {
      arGetSavedCameraId();
      arTtlGetObject(AR_LS_ARUCO_CFG, AR_CFG_TTL_MS);
      arTtlGetObject(AR_LS_CHARUCO_CFG, AR_CFG_TTL_MS);
      const calibKeys = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.startsWith(AR_LS_CALIB_PREFIX)) calibKeys.push(k);
      }
      calibKeys.forEach((k) => { arTtlGetObject(k, AR_CALIB_TTL_MS); });
    } catch (_) {}
  }

  arPruneExpiredStorage();
  arState.selectedDeviceId = arGetSavedCameraId();

  function arSafeJsonGet(key, fallback, ttlMs = AR_CFG_TTL_MS) {
    const val = arTtlGetObject(key, ttlMs);
    return val ? Object.assign({}, fallback, val) : Object.assign({}, fallback);
  }
  function arSafeJsonSet(key, val, ttlMs = AR_CFG_TTL_MS) {
    arTtlSet(key, val, ttlMs);
  }

  function arEnsureEngineScript() {
    if (window.XprobeAR) return Promise.resolve(window.XprobeAR);
    if (arState.enginePromise) return arState.enginePromise;
    arState.enginePromise = new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = './vendor/ar_engine.js';
      s.async = true;
      s.onload = () => {
        if (window.XprobeAR) {
          arState.engineLoaded = true;
          resolve(window.XprobeAR);
        } else {
          reject(new Error('ar_engine.js loaded without XprobeAR global'));
        }
      };
      s.onerror = () => {
        arState.enginePromise = null;
        reject(new Error('Failed to load offline ./vendor/ar_engine.js'));
      };
      document.head.appendChild(s);
    });
    return arState.enginePromise;
  }

  async function arEnsureCv(statusCb) {
    const ar = await arEnsureEngineScript();
    if (!arState.arucoCfg) arState.arucoCfg = arSafeJsonGet(AR_LS_ARUCO_CFG, ar.DEFAULT_ARUCO_CFG);
    if (!arState.charucoCfg) arState.charucoCfg = arSafeJsonGet(AR_LS_CHARUCO_CFG, ar.DEFAULT_CHARUCO_CFG);
    if (arState.cv) return arState.cv;
    arState.cv = await ar.ensureCv(statusCb);
    return arState.cv;
  }

  function arBoardFingerprint() {
    const pcb = CP_DATA?.pcb;
    if (!pcb || !pcb.bbox) return '';
    const b = pcb.bbox.map(v => Number(v || 0).toFixed(2)).join(',');
    return `${b}_${(pcb.components || []).length}_${(pcb.nets || []).length}`;
  }

  function arLoadBoardAlignment() {
    const fp = arBoardFingerprint();
    if (!fp) {
      arState.alignData = { top: null, bottom: null };
      return;
    }
    try {
      const raw = sessionStorage.getItem(AR_LS_ALIGN_PREFIX + fp);
      if (raw) {
        const parsed = JSON.parse(raw);
        arState.alignData = { top: parsed?.top || null, bottom: parsed?.bottom || null };
      } else {
        arState.alignData = { top: null, bottom: null };
      }
    } catch (_) {
      arState.alignData = { top: null, bottom: null };
    }
  }

  function arSaveBoardAlignment() {
    const fp = arBoardFingerprint();
    if (!fp) return;
    try { sessionStorage.setItem(AR_LS_ALIGN_PREFIX + fp, JSON.stringify(arState.alignData)); } catch (_) {}
  }

  function arGetCalib(deviceId) {
    const key = AR_LS_CALIB_PREFIX + (deviceId || 'default');
    if (arState.calibCache.has(key)) {
      return arState.calibCache.get(key);
    }
    const val = arTtlGetObject(key, AR_CALIB_TTL_MS);
    arState.calibCache.set(key, val);
    return val;
  }

  function arSaveCalib(deviceId, calib) {
    const key = AR_LS_CALIB_PREFIX + (deviceId || 'default');
    try {
      if (!calib) localStorage.removeItem(key);
      else arTtlSet(key, calib, AR_CALIB_TTL_MS);
    } catch (_) {}
    if (!calib) arState.calibCache.delete(key);
    else arState.calibCache.set(key, calib);
    arUpdateCalibLabels({ announce: true });
  }

  function arDescribeCalibFallback(cal) {
    if (!cal || !Number.isFinite(Number(cal.rms))) return null;
    const rms = Number(cal.rms);
    const sampleCount = Number(cal.sampleCount) || 0;
    const approxMm = Math.max(0.02, rms * 0.2).toFixed(2);
    let grade = 'Good', color = '#38BDF8', short = 'Reliable lens calibration for normal benchtop PCB probing.';
    if (rms <= 0.5) { grade = 'Excellent'; color = '#34D399'; short = 'Sub-pixel lens accuracy — ideal for fine-pitch pads & pins.'; }
    else if (rms > 2.0) { grade = 'Poor'; color = '#F87171'; short = 'High lens distortion error. Reprint flat at 100% scale and capture 8–12 varied tilt angles.'; }
    else if (rms > 1.0) { grade = 'Fair'; color = '#FACC15'; short = 'Usable, though board edges may drift slightly. Recalibrate with more tilted angles.'; }
    return {
      grade, color, rms, sampleCount, approxMm, short,
      technical: `Average corner offset (RMS reprojection error) is ${rms} px across ${sampleCount} frames (~${approxMm} mm on a typical benchtop view). This measures how closely the camera lens & distortion model matches the real ChArUco grid — lower values mean sharper overlay alignment.`,
    };
  }

  function arGetCalibSummary(cal) {
    if (!cal) return null;
    if (window.XprobeAR?.cvEngine?.formatCalibrationSummary) {
      return window.XprobeAR.cvEngine.formatCalibrationSummary(cal);
    }
    return arDescribeCalibFallback(cal);
  }

  function arUpdateCalibLabels(opts = {}) {
    const cal = arGetCalib(arState.selectedDeviceId);
    const sum = arGetCalibSummary(cal);
    const txt = sum ? `${sum.grade} · ${sum.rms} px (${sum.sampleCount}f)` : 'Uncalibrated';
    if (arSbCalib) {
      arSbCalib.textContent = txt;
      arSbCalib.style.color = sum ? sum.color : '';
    }
    if (arCalibStatus) {
      arCalibStatus.textContent = txt;
      arCalibStatus.style.color = sum ? sum.color : '';
    }
    if (arCalibExplain) {
      if (!sum) {
        arCalibExplain.hidden = true;
        arCalibExplain.innerHTML = '';
      } else {
        arCalibExplain.hidden = false;
        arCalibExplain.innerHTML =
          `<div class="ar-calib-explain-head">` +
            `<span>Calibration Quality</span>` +
            `<span class="ar-calib-badge" style="background:${sum.color};">${escHtml(sum.grade)}</span>` +
          `</div>` +
          `<div>${escHtml(sum.short)}</div>` +
          `<div class="ar-calib-tech">${escHtml(sum.technical)}</div>` +
          `<div class="ar-calib-scale">&le;0.5 px Excellent &middot; &le;1.0 px Good &middot; &le;2.0 px Fair &middot; &gt;2.0 px Recalibrate</div>`;
      }
    }
    if (opts.announce) {
      const msg = sum
        ? `Calibration quality ${sum.grade}: ${sum.rms} px across ${sum.sampleCount} frames. ${sum.short}`
        : 'Camera calibration cleared. Status: Uncalibrated.';
      announceStatus(msg, { politeness: 'polite', dedupeKey: 'ar-calib-quality' });
    }
  }

  function arSetDiscreteStatus(statusKey, badgeText, announceText, politeness = 'polite') {
    if (arStatusBadge && badgeText !== undefined) {
      arStatusBadge.textContent = badgeText;
    }
    if (arState.lastDiscreteStatus !== statusKey) {
      arState.lastDiscreteStatus = statusKey;
      if (announceText) {
        announceStatus(announceText, { politeness, dedupeKey: 'ar-status' });
      }
    }
  }

  function arActiveSide() {
    return arState.sideMode === 'auto' ? arState.detectedSide : arState.sideMode;
  }

  function arUpdateToolbarVisuals() {
    if (arStatusBadge) {
      if (arState.running) {
        arStatusBadge.textContent = `Live ${Math.round(arState.fpsVal)}FPS`;
        arStatusBadge.classList.add('live');
      } else {
        arStatusBadge.textContent = 'Idle';
        arStatusBadge.classList.remove('live');
      }
    }
    if (arFreezeBtn) {
      arFreezeBtn.classList.toggle('active', arState.running);
      arFreezeBtn.setAttribute('aria-pressed', arState.running ? 'true' : 'false');
      arFreezeBtn.innerHTML = arState.running ? AR_PAUSE_SVG : AR_PLAY_SVG;
      const freezeHint = window.__XPROBE_SHORTCUTS__ ? window.__XPROBE_SHORTCUTS__.formatHint('F') : ' (F)';
      arFreezeBtn.title = arState.running ? `Stop Live AR${freezeHint}` : `Start Live AR${freezeHint}`;
    }
    if (arTorchBtn) {
      arTorchBtn.classList.toggle('active', arState.torchOn);
      arTorchBtn.setAttribute('aria-pressed', arState.torchOn ? 'true' : 'false');
      arTorchBtn.innerHTML = arState.torchOn ? AR_FLASHLIGHT_ON_SVG : AR_FLASHLIGHT_OFF_SVG;
      const torchHint = window.__XPROBE_SHORTCUTS__ ? window.__XPROBE_SHORTCUTS__.formatHint('T') : ' (T)';
      arTorchBtn.title = arState.torchOn ? `Camera torch on — click to disable${torchHint}` : `Camera torch off — click to enable${torchHint}`;
    }
    if (arWatermark) arWatermark.style.display = '';
    if (arHud) arHud.hidden = !arState.running;
    if (arFooterStatus) {
      const sideLabel = arActiveSide().toUpperCase();
      arFooterStatus.textContent = arState.running
        ? `Status: Live ${Math.round(arState.fpsVal)}FPS · Side: ${sideLabel} · Zoom: ${Math.round(arState.zoom * 100)}%`
        : 'Status: Idle';
    }
  }

  function arBuildBoardSideReference(side) {
    const pcb = CP_DATA?.pcb;
    if (!pcb || !pcb.bbox) return null;
    const W = 128, H = 128;
    const c = document.createElement('canvas');
    c.width = W; c.height = H;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, W, H);
    const [xmin, ymin, xmax, ymax] = pcb.bbox;
    const bw = Math.max(1e-3, xmax - xmin);
    const bh = Math.max(1e-3, ymax - ymin);
    const sx = W / bw, sy = H / bh;
    const toX = (x) => (side === 'bottom' ? (xmax - x) * sx : (x - xmin) * sx);
    const toY = (y) => (ymax - y) * sy;

    // Draw top or bottom copper pads + component footprints for distinctive edge fingerprint
    const wantRole = side === 'bottom' ? 'bot-copper' : 'top-copper';
    for (const lyr of pcb.layers || []) {
      if (lyr.group !== 'copper' && lyr.group !== 'silkscreen') continue;
      const nm = String(lyr.name || '').toLowerCase();
      const isTop = nm.includes('top') || nm.includes('f.cu') || nm.includes('f.silk') || get3dLayerRole(lyr) === 'top-copper';
      const isBot = nm.includes('bot') || nm.includes('b.cu') || nm.includes('b.silk') || get3dLayerRole(lyr) === 'bot-copper';
      if (side === 'top' && !isTop) continue;
      if (side === 'bottom' && !isBot) continue;
      ctx.fillStyle = lyr.group === 'silkscreen' ? '#f8fafc' : '#94a3b8';
      ctx.strokeStyle = lyr.group === 'silkscreen' ? '#f8fafc' : '#cbd5e1';
      ctx.lineWidth = 1;
      if (lyr.pads) {
        for (let i = 0; i < lyr.pads.length && i < 2000; i++) {
          const p = lyr.pads[i];
          const px = toX(p[0]), py = toY(p[1]);
          const rw = Math.max(1.2, (p[3] || 0.4) * sx);
          const rh = Math.max(1.2, (p[4] || 0.4) * sy);
          ctx.fillRect(px - rw * 0.5, py - rh * 0.5, rw, rh);
        }
      }
      if (lyr.lines) {
        ctx.beginPath();
        for (let i = 0; i < lyr.lines.length && i < 1500; i++) {
          const s = lyr.lines[i];
          ctx.moveTo(toX(s[0]), toY(s[1]));
          ctx.lineTo(toX(s[2]), toY(s[3]));
        }
        ctx.stroke();
      }
    }
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.2;
    for (const comp of pcb.components || []) {
      const cSide = String(comp.side || 'top').toLowerCase().startsWith('b') ? 'bottom' : 'top';
      if (cSide !== side) continue;
      if (comp.bbox && comp.bbox.length >= 4) {
        const x1 = toX(comp.bbox[0]), y1 = toY(comp.bbox[3]);
        const x2 = toX(comp.bbox[2]), y2 = toY(comp.bbox[1]);
        ctx.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
      }
    }
    return ctx.getImageData(0, 0, W, H);
  }

  function arEnsureBoardRefs() {
    const fp = arBoardFingerprint();
    if (!fp) {
      arState.refTopImgData = null;
      arState.refBotImgData = null;
      arState.refBoardKey = '';
      window.XprobeAR?.cvEngine?.clearBoardRefCache?.();
      arState.pcbTracker?.reset?.();
      return;
    }
    if (arState.refBoardKey === fp && arState.refTopImgData && arState.refBotImgData) return;
    window.XprobeAR?.cvEngine?.clearBoardRefCache?.();
    arState.refTopImgData = arBuildBoardSideReference('top');
    arState.refBotImgData = arBuildBoardSideReference('bottom');
    arState.refBoardKey = fp;
    arState.pcbTracker?.reset?.();
    arLoadBoardAlignment();
  }

  function arGetPcbShapeContours() {
    const pcb = CP_DATA?.pcb;
    if (!pcb || !pcb.bbox) return [];
    if (Array.isArray(pcb.profile) && pcb.profile.length) {
      const valid = pcb.profile.filter(c => c && Array.isArray(c.pts) && c.pts.length >= 3);
      if (valid.length) return valid;
    }
    // Fallback to edge.cuts / outline layer segments if profile array is absent
    const edgeLyr = (pcb.layers || []).find(l => /edge\.?cuts|outline|profile|board\.?edge/i.test(String(l.name || '')));
    if (edgeLyr && Array.isArray(edgeLyr.lines) && edgeLyr.lines.length) {
      return edgeLyr.lines.map(s => ({ i: 1, pts: [[s[0], s[1]], [s[2], s[3]]], open: true }));
    }
    const [x0, y0, x1, y1] = pcb.bbox;
    return [{ i: 1, pts: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]] }];
  }

  function syncArSelection() {
    if (!arState.mounted) {
      arState.selectionUiDirty = true;
      return;
    }
    arState.selectionUiDirty = false;
    if (arCompListDirty) renderArComponentList();
    else syncComponentListSelection(arCompList, v3d.selectedRefs, 'data-ar-ref');
    if (CP_DATA) {
      if (arNetsDirty) buildArNetsPanel();
      else syncNetListSelection();
      if (arPropsDirty) flushArPropsOutput();
      return;
    }
    if (!arProps) return;
    if (arPropsType) arPropsType.textContent = 'Board Info';
    arProps.innerHTML = '<div class="ar-sb-props-empty">Click any component, pin, pad, track, via, or net in SCH, PCB, 3D, or Live AR to cross-probe both ways.</div>';
  }

  // Project PCB selection highlights (same primitives & colors as 2D PCB view) through H_pcbToCanvas
  function drawArProjectedSelection(ctx, H_pcbToCanvas, activeSide) {
    const pcb = CP_DATA?.pcb;
    if (!pcb || !state.selection || !state.selection.length || !H_pcbToCanvas) return;
    const arMath = window.XprobeAR?.math;
    if (!arMath) return;

    const proj = (x, y) => arMath.projectPt(H_pcbToCanvas, x, y);
    const alpha = Math.max(0.25, Math.min(1, (Number(arOptOpacity?.value) || 88) / 100));

    // Resolve selected nets, components, and pins identically to 2D/3D PCB view
    const netIdxSet = new Set();
    const compTargets = [];
    const pinTargets = [];
    for (const sel of state.selection) {
      if (sel.type === 'net') {
        const idx = ownGet(netNameToIdx, sel.id);
        if (typeof idx === 'number') netIdxSet.add(idx);
      } else if (sel.type === 'comp') {
        const c = ownGet(compByRef, sel.id);
        if (c) compTargets.push(c);
      } else if (sel.type === 'pin') {
        const c = ownGet(compByRef, sel.ref);
        const p = c?.pins?.find(pp => String(pp.pin) === String(sel.pin));
        if (p) pinTargets.push({ x: p.x, y: p.y, side: c.side || 'top', label: sel.id });
        if (sel.net) {
          const idx = ownGet(netNameToIdx, sel.net);
          if (typeof idx === 'number') netIdxSet.add(idx);
        }
      }
    }

    // Estimate screen pixels per mm around board center so tracks/arcs/pads render at true copper thickness
    const cxBoard = pcb.bbox ? (pcb.bbox[0] + pcb.bbox[2]) * 0.5 : 0;
    const cyBoard = pcb.bbox ? (pcb.bbox[1] + pcb.bbox[3]) * 0.5 : 0;
    const c0 = proj(cxBoard, cyBoard);
    const cx1 = proj(cxBoard + 1, cyBoard);
    const cy1 = proj(cxBoard, cyBoard + 1);
    const pxPerMm = (c0 && cx1 && cy1)
      ? Math.max(0.5, (Math.hypot(cx1[0] - c0[0], cx1[1] - c0[1]) + Math.hypot(cy1[0] - c0[0], cy1[1] - c0[1])) * 0.5)
      : 4.0;
    const DEG2RAD = Math.PI / 180;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    const currentSideOnly = Boolean(arOptCurrentSideOnly?.checked);

    // 1. Selected net copper layers (zones, tracks, arcs, pads/vias — matching 2D PCB view)
    if (netIdxSet.size) {
      const budgetStart = performance.now();
      const orderedLayers = [];
      const wantRole = activeSide === 'bottom' ? 'bot-copper' : 'top-copper';
      for (const lyr of pcb.layers || []) {
        if (lyr.group !== 'copper' && lyr.group !== 'drill') continue;
        const role = get3dLayerRole(lyr);
        if (currentSideOnly && role !== wantRole) continue;
        const opp = (activeSide === 'top' && role === 'bot-copper') || (activeSide === 'bottom' && role === 'top-copper');
        orderedLayers.push({ lyr, isOppositeSide: opp });
      }
      // Draw opposite side underneath, active side & drills on top
      orderedLayers.sort((a, b) => (a.isOppositeSide === b.isOppositeSide ? 0 : (a.isOppositeSide ? 1 : -1)));

      for (const { lyr, isOppositeSide } of orderedLayers) {
        if (performance.now() - budgetStart > 16) break;
        const isDrill = lyr.group === 'drill';
        const isCu = lyr.group === 'copper';
        const baseColor = isDrill ? '#38BDF8' : (lyr.color || '#FACC15');
        const hiColor = brightenHex(baseColor, 1.35);
        const hiPolyColor = hexToRgba(baseColor, (isOppositeSide ? 0.35 : 0.65) * (state.objects?.zonesAlpha ?? 0.7));

        let estItems = 0;
        for (const nidx of netIdxSet) {
          estItems += (lyr._byNetLines?.get(nidx)?.length || 0) + (lyr._byNetPads?.get(nidx)?.length || 0);
        }
        const useGlow = estItems <= 250;

        ctx.save();
        if (isOppositeSide) ctx.globalAlpha = alpha * 0.45;

        // Zones (evenodd multi-contour fill + bright outline)
        if (isCu && lyr.polys && lyr._byNetPolys) {
          ctx.fillStyle = hiPolyColor;
          ctx.strokeStyle = hiColor;
          ctx.lineWidth = 1.6;
          let polyCount = 0;
          for (const nidx of netIdxSet) {
            const arr = lyr._byNetPolys.get(nidx);
            if (!arr) continue;
            for (let pi = 0; pi < arr.length && polyCount < 120; pi++, polyCount++) {
              const poly = arr[pi];
              const rings = poly.c ? poly.c.map(c => c.pts) : (poly.o ? [poly.o] : []);
              ctx.beginPath();
              let anyRing = false;
              for (const pts of rings) {
                if (!pts || pts.length < 3) continue;
                let started = false;
                for (let k = 0; k < pts.length; k++) {
                  const sp = proj(pts[k][0], pts[k][1]);
                  if (!sp) continue;
                  if (!started) { ctx.moveTo(sp[0], sp[1]); started = true; anyRing = true; }
                  else ctx.lineTo(sp[0], sp[1]);
                }
                if (started) ctx.closePath();
              }
              if (anyRing) {
                ctx.fill('evenodd');
                ctx.stroke();
              }
            }
          }
        }

        if (useGlow) {
          ctx.shadowColor = baseColor;
          ctx.shadowBlur = isOppositeSide ? 4 : 10;
        } else {
          ctx.shadowBlur = 0;
        }

        // Tracks & Arcs at real copper width (never a thin hairline)
        if (isCu && (lyr._byNetLines || lyr._byNetArcs)) {
          ctx.strokeStyle = hiColor;
          if (isOppositeSide) ctx.setLineDash([6, 4]);
          const widthBuckets = new Map();
          const minHiPx = Math.max(3.5, 0.25 * pxPerMm);
          let segCount = 0;
          if (lyr._byNetLines) {
            for (const nidx of netIdxSet) {
              const arr = lyr._byNetLines.get(nidx);
              if (!arr) continue;
              for (let si = 0; si < arr.length && segCount < 900; si++, segCount++) {
                const seg = arr[si];
                const lwPx = Math.max(minHiPx, (seg[4] || 0.2) * pxPerMm * 1.15);
                const qKey = Math.round(lwPx * 2);
                let bucket = widthBuckets.get(qKey);
                if (!bucket) { bucket = { w: lwPx, segs: [] }; widthBuckets.set(qKey, bucket); }
                bucket.segs.push(seg);
              }
            }
          }
          for (const b of widthBuckets.values()) {
            ctx.lineWidth = b.w;
            ctx.beginPath();
            for (const seg of b.segs) {
              const a = proj(seg[0], seg[1]);
              const c = proj(seg[2], seg[3]);
              if (a && c) {
                ctx.moveTo(a[0], a[1]);
                ctx.lineTo(c[0], c[1]);
              }
            }
            ctx.stroke();
          }
          if (lyr._byNetArcs && lyr.arcs && lyr._arcMeta) {
            for (const nidx of netIdxSet) {
              const arcIdxs = lyr._byNetArcs.get(nidx);
              if (!arcIdxs) continue;
              for (const ai of arcIdxs) {
                const arc = lyr.arcs[ai];
                const m = lyr._arcMeta[ai];
                if (!arc || !m) continue;
                ctx.lineWidth = Math.max(minHiPx, (arc[7] || 0.2) * pxPerMm * 1.15);
                let span = m.ea - m.sa;
                if (m.acw && span > 0) span -= Math.PI * 2;
                else if (!m.acw && span < 0) span += Math.PI * 2;
                const steps = Math.max(6, Math.min(24, Math.ceil(Math.abs(span) / 0.25)));
                ctx.beginPath();
                let started = false;
                for (let k = 0; k <= steps; k++) {
                  const ang = m.sa + (span * k) / steps;
                  const sp = proj(arc[4] + m.r * Math.cos(ang), arc[5] + m.r * Math.sin(ang));
                  if (!sp) continue;
                  if (!started) { ctx.moveTo(sp[0], sp[1]); started = true; }
                  else ctx.lineTo(sp[0], sp[1]);
                }
                if (started) ctx.stroke();
              }
            }
          }
          ctx.setLineDash([]);
        }

        // Pads & Vias projected with actual pad shape (rect/oblong/circle/ring) + highlight ring
        if (lyr._byNetPads) {
          ctx.fillStyle = hiColor;
          const ringPads = [];
          let padCount = 0;
          for (const nidx of netIdxSet) {
            const arr = lyr._byNetPads.get(nidx);
            if (!arr) continue;
            for (let pi = 0; pi < arr.length && padCount < 600; pi++, padCount++) {
              const p = arr[pi];
              const px = p[0], py = p[1], st = p[2];
              const pw = Math.max(p[3] || 0.4, 0.35), ph = Math.max(p[4] || 0.4, 0.35);
              const rot = -(p[5] || 0) * DEG2RAD;
              const isVia = isDrill || p[7] === 1;
              if (st === 0 || st === 3) {
                const cPt = proj(px, py);
                const ePt = proj(px + pw * 0.5, py);
                if (!cPt) continue;
                const rad = ePt ? Math.max(4.5, Math.min(26, Math.hypot(ePt[0] - cPt[0], ePt[1] - cPt[1]))) : 5.5;
                ctx.beginPath();
                ctx.arc(cPt[0], cPt[1], rad, 0, Math.PI * 2);
                ctx.fill();
                ringPads.push({ kind: 'circle', c: cPt, r: rad + 1.5 });
                if (isVia && rad >= 4.5) {
                  ctx.save();
                  ctx.shadowBlur = 0;
                  ctx.fillStyle = '#0D1117';
                  ctx.beginPath();
                  ctx.arc(cPt[0], cPt[1], Math.max(1.8, rad * 0.42), 0, Math.PI * 2);
                  ctx.fill();
                  ctx.restore();
                }
              } else {
                const ca = Math.cos(rot), sa = Math.sin(rot);
                const hw = Math.max(pw * 0.5, 2.2 / pxPerMm);
                const hh = Math.max(ph * 0.5, 2.2 / pxPerMm);
                const ux = hw * ca, uy = hw * sa, vx = -hh * sa, vy = hh * ca;
                const corners = [
                  proj(px - ux - vx, py - uy - vy),
                  proj(px + ux - vx, py + uy - vy),
                  proj(px + ux + vx, py + uy + vy),
                  proj(px - ux + vx, py - uy + vy),
                ];
                if (corners.some(pt => !pt)) continue;
                ctx.beginPath();
                ctx.moveTo(corners[0][0], corners[0][1]);
                ctx.lineTo(corners[1][0], corners[1][1]);
                ctx.lineTo(corners[2][0], corners[2][1]);
                ctx.lineTo(corners[3][0], corners[3][1]);
                ctx.closePath();
                ctx.fill();
                ringPads.push({ kind: 'quad', pts: corners });
              }
            }
          }
          if (!isOppositeSide && ringPads.length) {
            ctx.shadowBlur = 0;
            ctx.strokeStyle = '#FFFFFF';
            ctx.lineWidth = 1.5;
            for (const rp of ringPads) {
              ctx.beginPath();
              if (rp.kind === 'circle') {
                ctx.arc(rp.c[0], rp.c[1], rp.r, 0, Math.PI * 2);
              } else {
                ctx.moveTo(rp.pts[0][0], rp.pts[0][1]);
                ctx.lineTo(rp.pts[1][0], rp.pts[1][1]);
                ctx.lineTo(rp.pts[2][0], rp.pts[2][1]);
                ctx.lineTo(rp.pts[3][0], rp.pts[3][1]);
                ctx.closePath();
              }
              ctx.stroke();
            }
          }
        }
        ctx.restore();
      }
    }

    // 2. Component footprints & pin markers
    for (const pc of compTargets) {
      const cSide = String(pc.side || 'top').toLowerCase().startsWith('b') ? 'bottom' : 'top';
      const opposite = cSide !== activeSide;
      if (currentSideOnly && opposite) continue;
      ctx.save();
      ctx.strokeStyle = '#FACC15';
      ctx.fillStyle = opposite ? 'rgba(250, 204, 21, 0.12)' : 'rgba(250, 204, 21, 0.28)';
      ctx.lineWidth = 2.6;
      if (opposite) ctx.setLineDash([6, 4]);

      let polyPts = null;
      if (pc.outline && pc.outline.length >= 3) {
        polyPts = pc.outline;
      } else if (pc.bbox && pc.bbox.length >= 4) {
        const [x0, y0, x1, y1] = pc.bbox;
        polyPts = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
      }
      if (polyPts) {
        ctx.beginPath();
        let started = false;
        for (const pt of polyPts) {
          const sp = proj(pt[0], pt[1]);
          if (!sp) continue;
          if (!started) { ctx.moveTo(sp[0], sp[1]); started = true; }
          else ctx.lineTo(sp[0], sp[1]);
        }
        if (started) { ctx.closePath(); ctx.fill(); ctx.stroke(); }
      }

      // Pins
      ctx.setLineDash([]);
      ctx.fillStyle = '#38BDF8';
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 1.2;
      for (const pin of pc.pins || []) {
        const sp = proj(pin.x, pin.y);
        if (!sp) continue;
        ctx.beginPath();
        ctx.arc(sp[0], sp[1], 3.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }

      // Crisp callout badge
      const center = proj(pc.x, pc.y);
      const refName = pc.refdes || pc.ref || '';
      if (center && refName) {
        const lbl = opposite ? `${refName} (${cSide.toUpperCase()})` : refName;
        ctx.font = 'bold 12px ui-monospace, monospace';
        const tw = ctx.measureText(lbl).width + 10;
        ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
        ctx.strokeStyle = '#FACC15';
        ctx.lineWidth = 1.4;
        ctx.fillRect(center[0] - tw * 0.5, center[1] - 24, tw, 18);
        ctx.strokeRect(center[0] - tw * 0.5, center[1] - 24, tw, 18);
        ctx.fillStyle = '#FACC15';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(lbl, center[0], center[1] - 15);
      }
      ctx.restore();
    }

    // 3. Selected pins
    for (const pt of pinTargets) {
      const pSide = String(pt.side || 'top').toLowerCase().startsWith('b') ? 'bottom' : 'top';
      if (currentSideOnly && pSide !== activeSide) continue;
      const sp = proj(pt.x, pt.y);
      if (!sp) continue;
      ctx.save();
      ctx.fillStyle = '#34D399';
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(sp[0], sp[1], 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.font = 'bold 11px ui-monospace, monospace';
      const tw = ctx.measureText(pt.label).width + 10;
      ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
      ctx.fillRect(sp[0] + 9, sp[1] - 9, tw, 18);
      ctx.fillStyle = '#34D399';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(pt.label, sp[0] + 14, sp[1]);
      ctx.restore();
    }

    ctx.restore();
  }

  async function arWaitVideoReady(videoEl, timeoutMs = 900) {
    if (!videoEl || videoEl.readyState >= 2) return;
    await new Promise((resolve) => {
      let done = false;
      const finish = () => { if (!done) { done = true; resolve(); } };
      videoEl.addEventListener('loadeddata', finish, { once: true });
      videoEl.addEventListener('playing', finish, { once: true });
      setTimeout(finish, timeoutMs);
    });
  }

  async function arProbeTrackTorchSupport(track) {
    if (!track) return false;
    let caps = typeof track.getCapabilities === 'function' ? track.getCapabilities() : null;
    if (caps?.torch) return true;
    // On some Android Chromium Camera2 builds, instantiating ImageCapture warms up photo/flash capabilities.
    if (typeof window.ImageCapture === 'function') {
      try {
        const ic = new window.ImageCapture(track);
        const photoCaps = typeof ic.getPhotoCapabilities === 'function'
          ? await ic.getPhotoCapabilities().catch(() => null)
          : null;
        if (photoCaps?.fillLightMode?.includes?.('flash') || photoCaps?.torch) return true;
      } catch (_) {}
      caps = typeof track.getCapabilities === 'function' ? track.getCapabilities() : null;
      if (caps?.torch) return true;
    }
    return false;
  }

  async function arTrySetTrackTorch(track, wantOn) {
    if (!track || typeof track.applyConstraints !== 'function') return false;
    const attempts = [
      { advanced: [{ torch: wantOn }] },
      { torch: wantOn },
    ];
    for (const c of attempts) {
      try {
        await track.applyConstraints(c);
        const settings = typeof track.getSettings === 'function' ? track.getSettings() : null;
        const caps = typeof track.getCapabilities === 'function' ? track.getCapabilities() : null;
        // If the browser exposes torch in settings, verify it actually took effect.
        if (settings && 'torch' in settings) {
          if (Boolean(settings.torch) === wantOn) return true;
        } else if (caps?.torch) {
          return true;
        }
      } catch (_) {}
    }
    return false;
  }

  async function arSwapStream(newStream) {
    const oldStream = arState.stream;
    arState.stream = newStream;
    if (arVideo) {
      arVideo.setAttribute('playsinline', '');
      arVideo.muted = true;
      arVideo.srcObject = newStream;
      try { await arVideo.play(); } catch (_) {}
      await arWaitVideoReady(arVideo, 700);
    }
    if (oldStream && oldStream !== newStream) {
      try { oldStream.getTracks().forEach(t => t.stop()); } catch (_) {}
    }
    try {
      const activeId = newStream?.getVideoTracks?.()[0]?.getSettings?.()?.deviceId;
      if (activeId) {
        arState.selectedDeviceId = activeId;
        arSetSavedCameraId(activeId);
      }
    } catch (_) {}
    refreshCameraList();
  }

  async function arApplyTorchConstraint(on) {
    if (arState.torchBusy) return;
    if (!arState.stream) {
      arState.torchOn = false;
      arUpdateToolbarVisuals();
      return;
    }
    const track = arState.stream.getVideoTracks()[0];
    if (!track) return;

    arState.torchBusy = true;
    const wantOn = Boolean(on);
    try {
      await arWaitVideoReady(arVideo, 900);

      // 1. Try on the currently active track first.
      const hasTorch = await arProbeTrackTorchSupport(track);
      if (hasTorch) {
        const applied = await arTrySetTrackTorch(track, wantOn);
        if (applied) {
          arState.torchOn = wantOn;
          if (arFooterStatus) arFooterStatus.textContent = wantOn ? 'Status: Torch on' : 'Status: Torch off';
          arUpdateToolbarVisuals();
          return;
        }
      }

      // 2. Workaround for Android Chromium HAL bug where turning torch OFF gets ignored:
      //    stop & re-acquire the same camera track to force the hardware LED off.
      if (!wantOn) {
        const prevId = track.getSettings?.()?.deviceId || arState.selectedDeviceId || '';
        try { arState.stream.getTracks().forEach(t => t.stop()); } catch (_) {}
        arState.stream = null;
        const reopenConstraints = {
          audio: false,
          video: prevId
            ? { deviceId: { exact: prevId }, width: { ideal: 1280 }, height: { ideal: 720 } }
            : { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
        };
        try {
          const fresh = await navigator.mediaDevices.getUserMedia(reopenConstraints);
          await arSwapStream(fresh);
        } catch (_) {}
        arState.torchOn = false;
        if (arFooterStatus) arFooterStatus.textContent = 'Status: Torch off';
        arUpdateToolbarVisuals();
        return;
      }

      // 3. Turning torch ON failed on the current track.
      //    On multi-camera Android phones (wide / ultrawide / telephoto / logical), only one rear lens
      //    typically exposes the hardware torch. Probe other rear lenses automatically.
      const settings = typeof track.getSettings === 'function' ? track.getSettings() : null;
      const currentId = settings?.deviceId || arState.selectedDeviceId || '';
      const currentLabel = track.label || 'active camera';
      const isFront = settings?.facingMode === 'user' || /front|user|selfie/i.test(currentLabel);

      let checkedCount = 1;
      if (navigator.mediaDevices?.enumerateDevices) {
        if (arFooterStatus) arFooterStatus.textContent = 'Status: Searching rear camera lens with torch…';
        const devices = await navigator.mediaDevices.enumerateDevices().catch(() => []);
        const rearCams = devices
          .filter(d => d.kind === 'videoinput' && d.deviceId && d.deviceId !== currentId)
          .filter(d => !/front|user|selfie/i.test(d.label || ''));
        // Prioritize primary back lens (often labeled "camera2 0, facing back" or containing "back"/"rear").
        rearCams.sort((a, b) => {
          const al = (a.label || '').toLowerCase();
          const bl = (b.label || '').toLowerCase();
          const score = (s) => (/\b0\b/.test(s) ? 4 : 0) + (/back|rear|environment/.test(s) ? 2 : 0) - (/wide|ultra|tele|macro|depth/.test(s) ? 1 : 0);
          return score(bl) - score(al);
        });

        const candidateSpecs = [];
        // Also try facingMode exact environment without deviceId (some Android HALs only expose torch on logical env camera).
        if (currentId) {
          candidateSpecs.push({ audio: false, video: { facingMode: { exact: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } } });
        }
        for (const cam of rearCams) {
          candidateSpecs.push({ audio: false, video: { deviceId: { exact: cam.deviceId }, width: { ideal: 1280 }, height: { ideal: 720 } } });
        }

        if (candidateSpecs.length) {
          // Android Camera2 usually allows only one open camera stream at a time; release current track before probing.
          try { arState.stream.getTracks().forEach(t => t.stop()); } catch (_) {}
          arState.stream = null;
          let foundStream = null;

          for (const spec of candidateSpecs) {
            if (!arState.mounted || !arState.running) break;
            let candStream = null;
            try {
              candStream = await navigator.mediaDevices.getUserMedia(spec);
              checkedCount++;
              const candTrack = candStream.getVideoTracks()[0];
              if (candTrack) {
                if (arVideo) {
                  arVideo.srcObject = candStream;
                  try { await arVideo.play(); } catch (_) {}
                  await arWaitVideoReady(arVideo, 600);
                }
                const okCap = await arProbeTrackTorchSupport(candTrack);
                if (okCap && await arTrySetTrackTorch(candTrack, true)) {
                  foundStream = candStream;
                  break;
                }
              }
            } catch (_) {}
            if (candStream) {
              try { candStream.getTracks().forEach(t => t.stop()); } catch (_) {}
            }
          }

          if (foundStream) {
            await arSwapStream(foundStream);
            arState.torchOn = true;
            const newLabel = foundStream.getVideoTracks()[0]?.label || 'rear camera';
            if (arFooterStatus) arFooterStatus.textContent = `Status: Torch on (${newLabel})`;
            arUpdateToolbarVisuals();
            return;
          }

          // Restore original camera stream since no rear lens exposed torch.
          if (arState.mounted && arState.running) {
            try {
              const restore = await navigator.mediaDevices.getUserMedia({
                audio: false,
                video: currentId
                  ? { deviceId: { exact: currentId }, width: { ideal: 1280 }, height: { ideal: 720 } }
                  : { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
              });
              await arSwapStream(restore);
            } catch (_) {}
          }
        }
      }

      arState.torchOn = false;
      if (arFooterStatus) {
        arFooterStatus.textContent = isFront
          ? 'Status: Front camera has no torch — switch to a rear camera in Camera Setup'
          : `Status: Torch not exposed by browser on ${currentLabel} (checked ${checkedCount} lens${checkedCount === 1 ? '' : 'es'})`;
      }
    } catch (_) {
      arState.torchOn = false;
      if (arFooterStatus) arFooterStatus.textContent = 'Status: Torch not supported by this camera';
    } finally {
      arState.torchBusy = false;
      arUpdateToolbarVisuals();
    }
  }

  let arPermStatusObj = null;

  function arHidePermCard() {
    if (arPermCard) {
      arPermCard.hidden = true;
      arPermCard.classList.remove('is-ready');
    }
  }

  function arShowPermCard({ title, summary, steps, note, showReload = false, isReady = false }) {
    if (!arPermCard) return;
    arPermCard.classList.toggle('is-ready', Boolean(isReady));
    if (arPermTitle) arPermTitle.textContent = title;
    if (arPermSummary) arPermSummary.textContent = summary;
    if (arPermSteps) {
      arPermSteps.innerHTML = '';
      (steps || []).forEach((html) => {
        const li = document.createElement('li');
        li.innerHTML = html;
        arPermSteps.appendChild(li);
      });
      arPermSteps.hidden = !steps || !steps.length;
    }
    if (arPermNote) {
      arPermNote.innerHTML = note || '';
      arPermNote.hidden = !note;
    }
    if (arPermReload) arPermReload.hidden = !showReload;
    arPermCard.hidden = false;
  }

  function arAttachCameraPermWatcher(permStatus) {
    if (!permStatus || arPermStatusObj === permStatus) return;
    arPermStatusObj = permStatus;
    try {
      permStatus.onchange = () => {
        if (permStatus.state === 'granted' && arPermCard && !arPermCard.hidden) {
          arSetDiscreteStatus('ready', 'Ready', 'Live AR: Camera permission granted. Ready.', 'polite');
          if (arFooterStatus) arFooterStatus.textContent = 'Status: Camera permission granted — tap Try Again to start Live AR';
          arShowPermCard({
            title: 'Camera Permission Granted',
            summary: 'Camera access is now enabled for this app.',
            steps: [],
            note: 'Tap Try Again below to start Live AR (rear camera + torch).',
            isReady: true,
          });
        }
      };
    } catch (_) {}
  }

  function arResetTracker() {
    arState.pcbTracker?.reset?.();
  }

  function arHideTooltip() {
    if (arTooltip) arTooltip.style.display = 'none';
    arState.lastHoverAr = null;
  }

  function arSyncAlignModeButtons() {
    const mode = arState.alignWizard ? arState.alignWizard.mode : null;
    const pairs = [
      [arBtnAlign2, 2],
      [arBtnAlign4, 4],
      [arBtnAlignShape, 'shape'],
    ];
    for (const [btn, m] of pairs) {
      if (!btn) continue;
      const isAct = mode === m;
      btn.classList.toggle('active', isAct);
      btn.setAttribute('aria-pressed', isAct ? 'true' : 'false');
    }
    if (arAlignConfirm) arAlignConfirm.hidden = mode !== 'shape';
    if (arCanvas) {
      if (mode === 2 || mode === 4) arCanvas.style.cursor = 'crosshair';
      else if (mode === 'shape') arCanvas.style.cursor = 'move';
      else arCanvas.style.cursor = '';
    }
  }

  const AR_PAUSED_HIDDEN_STATUS = 'Status: Live AR paused (tab hidden) — click Start to resume';

  function arAbortIfHiddenOrUnmounted() {
    const hidden = document.visibilityState === 'hidden';
    if (!arState.mounted || hidden || !arState.stream) {
      if (arState.stream || arState.running) stopLiveAr();
      if (hidden && arFooterStatus) {
        arFooterStatus.textContent = AR_PAUSED_HIDDEN_STATUS;
        announceStatus(AR_PAUSED_HIDDEN_STATUS, { politeness: 'polite', dedupeKey: 'ar-footer-paused' });
      }
      return true;
    }
    return false;
  }

  function arSyncCanvasSize() {
    if (!arCanvas) return;
    const rect = arCanvas.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      arState.canvasW = Math.max(1, Math.round(rect.width));
      arState.canvasH = Math.max(1, Math.round(rect.height));
    }
  }

  if (arCanvas) {
    if (typeof ResizeObserver === 'function') {
      const arResizeObs = new ResizeObserver((entries) => {
        const entry = entries && entries[0];
        const cr = entry && entry.contentRect;
        if (cr && cr.width > 0 && cr.height > 0) {
          arState.canvasW = Math.max(1, Math.round(cr.width));
          arState.canvasH = Math.max(1, Math.round(cr.height));
        } else {
          arSyncCanvasSize();
        }
      });
      arResizeObs.observe(arCanvas);
    } else {
      window.addEventListener('resize', arSyncCanvasSize);
    }
  }

  function stopLiveAr() {
    arState.sessionToken += 1;
    const wasActive = arState.running || Boolean(arState.stream) || arState.lastDiscreteStatus === 'requesting' || arState.lastDiscreteStatus === 'loading-cv';
    arState.running = false;
    arState.torchOn = false;
    arState.alignWizard = null;
    arState.lastCharucoState = '';
    arResetTracker();
    window.XprobeAR?.cvEngine?.clearBoardRefCache?.();
    arHideTooltip();
    arSyncAlignModeButtons();
    if (arAlignBanner) arAlignBanner.hidden = true;
    if (arState.rvfcId && arVideo && typeof arVideo.cancelVideoFrameCallback === 'function') {
      try { arVideo.cancelVideoFrameCallback(arState.rvfcId); } catch (_) {}
    }
    arState.rvfcId = 0;
    if (arState.rafId) {
      cancelAnimationFrame(arState.rafId);
      arState.rafId = 0;
    }
    arState.lastVideoTime = -1;
    if (arState.stream) {
      try { arState.stream.getTracks().forEach(t => t.stop()); } catch (_) {}
      arState.stream = null;
    }
    if (arVideo) arVideo.srcObject = null;
    if (arCanvas) {
      arCanvas.style.cursor = '';
      const ctx = arCanvas.getContext('2d');
      if (ctx) ctx.clearRect(0, 0, arCanvas.width, arCanvas.height);
    }
    if (arState.procCanvas) {
      const pCtx = arState.procCanvas.getContext('2d');
      if (pCtx) pCtx.clearRect(0, 0, arState.procCanvas.width, arState.procCanvas.height);
      arState.procCanvas.width = 0;
      arState.procCanvas.height = 0;
    }
    arState.fpsVal = 0;
    arState.lastMarkers = [];
    arState.lastHMatToImg = null;
    arState.lastHImgToMat = null;
    arState.lastHImgToCanvas = null;
    arState.lastHPcbToCanvas = null;
    arState.lastCharucoDet = null;
    if (arCalibCaptureBtn) arCalibCaptureBtn.disabled = true;
    if (arSetupPreviewHint) {
      arSetupPreviewHint.textContent = 'Start Live AR and show your printed 100%-scale ChArUco board to capture calibration frames.';
    }
    if (wasActive) {
      arSetDiscreteStatus('idle', 'Idle', 'Live AR stopped. Status: Idle.', 'polite');
    } else {
      arState.lastDiscreteStatus = 'idle';
    }
    arUpdateToolbarVisuals();
  }

  async function startLiveAr() {
    if (!arState.mounted) return;
    if (arState.running) return;
    const sessionToken = ++arState.sessionToken;
    arHidePermCard();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      arSetDiscreteStatus('no-camera-api', 'No Camera API', 'Live AR: No Camera API. Camera API is not available (HTTPS or localhost is necessary).', 'assertive');
      if (arFooterStatus) arFooterStatus.textContent = 'Status: Camera API is not available (HTTPS or localhost is necessary)';
      arShowPermCard({
        title: 'Camera API Unavailable',
        summary: 'This page is not active in a secure HTTPS context.',
        steps: [
          'Open <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> on <strong>HTTPS</strong> (for example, <code>https://xprobe.jackdojade.top/</code>) instead of HTTP.',
        ],
        note: 'Browsers deactivate camera and torch APIs on insecure HTTP origins.',
      });
      return;
    }

    // Request camera permission immediately within the synchronous user gesture
    // (mobile PWAs / iOS Safari drop transient activation if we await WASM init first).
    arSetDiscreteStatus('requesting', 'Requesting…', 'Live AR: Requesting camera permission.', 'polite');
    if (arFooterStatus) arFooterStatus.textContent = 'Status: Requesting camera permission…';

    const constraints = {
      audio: false,
      video: arState.selectedDeviceId
        ? { deviceId: { exact: arState.selectedDeviceId }, width: { ideal: 1280 }, height: { ideal: 720 } }
        : { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
    };

    const streamPromise = navigator.mediaDevices.getUserMedia(constraints)
      .catch((err) => {
        if (err && (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError' || err.name === 'SecurityError')) {
          throw err;
        }
        return navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: 'environment' } });
      })
      .catch((err) => {
        if (err && (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError' || err.name === 'SecurityError')) {
          throw err;
        }
        return navigator.mediaDevices.getUserMedia({ audio: false, video: true });
      });

    let stream = null;
    try {
      stream = await streamPromise;
    } catch (err) {
      if (sessionToken !== arState.sessionToken) return;
      const errName = err?.name || 'PermissionDenied';
      const errMsg = String(err?.message || '').trim();
      const errLower = errMsg.toLowerCase();
      const fp = document.permissionsPolicy || document.featurePolicy;
      const policyAllowed = typeof fp?.allowsFeature === 'function' ? fp.allowsFeature('camera') : true;
      let permState = 'unknown';
      try {
        if (navigator.permissions?.query) {
          const p = await navigator.permissions.query({ name: 'camera' });
          if (sessionToken !== arState.sessionToken) return;
          permState = p?.state || 'unknown';
          arAttachCameraPermWatcher(p);
        }
      } catch (_) {}
      if (sessionToken !== arState.sessionToken) return;

      const host = location.host || 'this site';
      const isAndroid = /android/i.test(navigator.userAgent || '');
      const isStandalone = Boolean(
        window.matchMedia?.('(display-mode: standalone)')?.matches ||
        window.matchMedia?.('(display-mode: minimal-ui)')?.matches ||
        navigator.standalone
      );

      arSetDiscreteStatus('blocked', 'Blocked', 'Live AR: Camera access blocked.', 'assertive');

      if (!policyAllowed || errLower.includes('permissions policy') || errLower.includes('feature policy')) {
        if (arFooterStatus) arFooterStatus.textContent = 'Status: Camera blocked by Permissions-Policy header or stale cache';
        arShowPermCard({
          title: 'Camera Blocked by Page Policy',
          summary: `This page was loaded with a Permissions-Policy header that blocks camera access (${errName}${errMsg ? ': ' + errMsg : ''}).`,
          steps: [
            'Tap <strong>Reload &amp; Clear Cache</strong> below to fetch the latest page headers from the server.',
            'If you self-host <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>, ensure your server sends <code>Permissions-Policy: camera=(self)</code> (not <code>camera=()</code>).',
          ],
          note: 'Older cached versions of the PWA had camera=() in their headers; reloading clears the stale cache.',
          showReload: true,
        });
        return;
      }

      const isSystemDenied = errLower.includes('system') || (errName === 'NotAllowedError' && permState === 'prompt' && !errLower.includes('dismiss'));
      const isDismissed = errLower.includes('dismiss');

      if (isDismissed) {
        if (arFooterStatus) arFooterStatus.textContent = `Status: Camera prompt dismissed (${errName})`;
        arShowPermCard({
          title: 'Camera Prompt Dismissed',
          summary: 'The camera permission prompt was closed before access was granted.',
          steps: [
            'Tap <strong>Try Again</strong> below and choose <strong>Allow</strong> when prompted.',
            ...(isAndroid ? ['If the prompt cannot be tapped, temporarily disable any floating overlay / screen dimmer apps on Android.'] : []),
          ],
          note: 'Torch (flashlight) does not have a separate permission — it unlocks automatically with the rear camera.',
        });
        return;
      }

      if (isAndroid) {
        const reasonText = permState === 'denied'
          ? `Camera is blocked for ${host} in your browser's Site Settings.`
          : isSystemDenied
            ? 'Android blocked camera access at the browser app or system level.'
            : `Camera access was not granted (${errName}${errMsg ? ': ' + errMsg : ''}).`;
        if (arFooterStatus) {
          arFooterStatus.textContent = permState === 'denied'
            ? `Status: Camera blocked for ${host} — allow in Chrome Site Settings & Android Chrome Permissions`
            : `Status: Camera not allowed (${errName}${errMsg ? ': ' + errMsg : ''}) — allow in Android Chrome Permissions`;
        }
        arShowPermCard({
          title: 'Camera Permission Needed (Android PWA)',
          summary: reasonText,
          steps: [
            'Open <strong>Android Settings → Apps → Chrome</strong> (or the browser you used to install <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>, <em>not</em> the <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> PWA entry) → <strong>Permissions → Camera → Allow only while using the app</strong>.',
            `Open <strong>Chrome</strong> → <strong>⋮ → Settings → Site settings → Camera</strong> → find <strong>${host}</strong> and set it to <strong>Allow</strong> (or tap <strong>Copy Site URL</strong>, open it in Chrome, tap the tune/lock icon left of the address bar → <strong>Permissions → Camera → Allow</strong>).`,
            'Ensure Android Quick Settings → <strong>Camera access</strong> is turned <strong>ON</strong>, then return here and tap <strong>Try Again</strong>.',
          ],
          note: isStandalone
            ? 'Why Camera &amp; Torch are missing from Android → Apps → <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> → Permissions: installed PWAs (WebAPKs) inherit camera permission from the browser that installed them, and Torch has no separate permission — it activates automatically once rear camera access is granted.'
            : 'Torch has no separate permission on Android — it activates automatically once rear camera access is granted.',
        });
        return;
      }

      if (arFooterStatus) {
        arFooterStatus.textContent = `Status: Camera permission denied (${errName}${errMsg ? ': ' + errMsg : ''})`;
      }
      arShowPermCard({
        title: 'Camera Permission Denied',
        summary: `Camera access was blocked (${errName}${errMsg ? ': ' + errMsg : ''}).`,
        steps: [
          `Allow <strong>Camera</strong> for <strong>${host}</strong> in your browser's Site Settings (click the lock/tune icon in the address bar).`,
          'Ensure your operating system grants camera access to your browser, then click <strong>Try Again</strong>.',
        ],
        note: 'Torch (flashlight) is controlled through the rear camera stream and does not require a separate permission.',
      });
      return;
    }

    if (sessionToken !== arState.sessionToken) {
      if (stream) {
        try { stream.getTracks().forEach(t => t.stop()); } catch (_) {}
      }
      return;
    }
    arState.stream = stream;

    if (arAbortIfHiddenOrUnmounted()) return;

    // Sync active camera deviceId (e.g. rear environment camera) so refreshCameraList does not overwrite it with cams[0] (front camera on Android).
    try {
      const activeTrack = arState.stream.getVideoTracks()[0];
      const activeId = activeTrack?.getSettings?.()?.deviceId;
      if (activeId) {
        arState.selectedDeviceId = activeId;
        arSetSavedCameraId(activeId);
      }
    } catch (_) {}

    arSetDiscreteStatus('loading-cv', 'Loading CV…', 'Live AR: Loading computer vision engine.', 'polite');
    try {
      await arEnsureCv((msg) => {
        if (arFooterStatus && arState.stream && document.visibilityState !== 'hidden') {
          if (sessionToken !== arState.sessionToken) return;
          arFooterStatus.textContent = `Status: ${msg}`;
        }
      });
    } catch (err) {
      if (arAbortIfHiddenOrUnmounted()) return;
      if (sessionToken !== arState.sessionToken) return;
      stopLiveAr();
      arSetDiscreteStatus('engine-error', 'Engine Error', `Live AR: Engine Error. ${err.message || 'OpenCV failed to load'}`, 'assertive');
      if (arFooterStatus) arFooterStatus.textContent = `Status: ${err.message || 'OpenCV failed to load'}`;
      return;
    }

    if (sessionToken !== arState.sessionToken) return;
    if (arAbortIfHiddenOrUnmounted()) return;

    arEnsureBoardRefs();
    arUpdateCalibLabels();
    refreshCameraList();
    if (arVideo) {
      arVideo.setAttribute('playsinline', '');
      arVideo.muted = true;
      arVideo.srcObject = arState.stream;
      try { await arVideo.play(); } catch (_) {}
    }
    if (sessionToken !== arState.sessionToken) return;
    if (arAbortIfHiddenOrUnmounted()) return;
    arState.running = true;
    arState.fpsFrames = 0;
    arState.fpsLastTs = performance.now();
    arState.fpsVal = 0;
    arState.frameCounter = 0;
    arState.lastVideoTime = -1;
    arSyncCanvasSize();
    arSetDiscreteStatus('live', undefined, 'Live AR active.', 'polite');
    arUpdateToolbarVisuals();

    const useRvfc = Boolean(arVideo && typeof arVideo.requestVideoFrameCallback === 'function');
    const scheduleNext = () => {
      if (!arState.running || !arState.mounted) return;
      if (useRvfc) {
        arState.rvfcId = arVideo.requestVideoFrameCallback(loop);
      } else {
        arState.rafId = requestAnimationFrame(loop);
      }
    };
    const loop = () => {
      arState.rvfcId = 0;
      arState.rafId = 0;
      if (!arState.running || !arState.mounted) return;
      try {
        arProcessFrame();
      } catch (err) {
        console.error('[Live AR] frame error:', err);
      } finally {
        scheduleNext();
      }
    };
    scheduleNext();
  }

  function arProcessFrame() {
    if (!arVideo || arVideo.readyState < 2 || !arCanvas || !arState.cv || !window.XprobeAR) return;
    const vw = arVideo.videoWidth;
    const vh = arVideo.videoHeight;
    if (!vw || !vh) return;
    const curTime = arVideo.currentTime;
    if (Number.isFinite(curTime) && curTime === arState.lastVideoTime) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    let cw = arState.canvasW;
    let ch = arState.canvasH;
    if (!cw || !ch) {
      arSyncCanvasSize();
      cw = arState.canvasW;
      ch = arState.canvasH;
    }
    if (!cw || !ch) return;
    arState.lastVideoTime = Number.isFinite(curTime) ? curTime : -1;
    if (arCanvas.width !== Math.round(cw * dpr) || arCanvas.height !== Math.round(ch * dpr)) {
      arCanvas.width = Math.round(cw * dpr);
      arCanvas.height = Math.round(ch * dpr);
    }

    // Downscale frame for fast offline CV processing (max 640px wide)
    const procW = Math.min(640, vw);
    const procH = Math.round((procW / vw) * vh);
    if (arState.procCanvas.width !== procW || arState.procCanvas.height !== procH) {
      arState.procCanvas.width = procW;
      arState.procCanvas.height = procH;
    }
    const pCtx = arState.procCanvas.getContext('2d', { willReadFrequently: true });
    pCtx.drawImage(arVideo, 0, 0, procW, procH);
    const imgData = pCtx.getImageData(0, 0, procW, procH);

    const ar = window.XprobeAR;
    const botStartId = Number(arBotStartIdInput?.value ?? -1);
    const calib = arGetCalib(arState.selectedDeviceId);

    let frameGray = null;
    try {
      frameGray = ar.cvEngine.rgbaImageDataToGray
        ? ar.cvEngine.rgbaImageDataToGray(arState.cv, imgData)
        : null;
    } catch (_) {
      frameGray = null;
    }
    const frameInput = frameGray || imgData;
    let trackerRan = false;

    try {
    let det = null;
    try {
      det = ar.cvEngine.detectArucoGrid(arState.cv, frameInput, arState.arucoCfg, calib, botStartId);
    } catch (_) {
      det = null;
    }

    if (det && det.homographyMatToImg) {
      arState.lastMarkers = det.markers;
      arState.lastHMatToImg = ar.math.smoothHomography(arState.lastHMatToImg, det.homographyMatToImg, 0.45);
      arState.lastHImgToMat = ar.math.inv3x3(arState.lastHMatToImg);
      if (arState.sideMode === 'auto' && det.sideHint) {
        arState.detectedSide = det.sideHint;
      }
    } else if (det) {
      arState.lastMarkers = det.markers;
    }

    // Render live camera feed with digital zoom & pan
    const ctx = arCanvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = '#0b0d10';
    ctx.fillRect(0, 0, cw, ch);

    const baseScale = Math.min(cw / procW, ch / procH);
    const drawScale = baseScale * arState.zoom;
    const drawW = procW * drawScale;
    const drawH = procH * drawScale;
    const ox = (cw - drawW) * 0.5 + arState.panX;
    const oy = (ch - drawH) * 0.5 + arState.panY;

    ctx.drawImage(arVideo, ox, oy, drawW, drawH);

    // Transform from proc-image px -> canvas CSS px
    const H_imgToCanvas = [
      drawScale, 0, ox,
      0, drawScale, oy,
      0, 0, 1,
    ];
    arState.lastHImgToCanvas = H_imgToCanvas;

    // Draw detected ArUco markers
    if (arOptMarkers?.checked && arState.lastMarkers.length) {
      ctx.save();
      ctx.strokeStyle = '#34D399';
      ctx.lineWidth = 2;
      ctx.font = 'bold 11px ui-monospace, monospace';
      for (const mk of arState.lastMarkers) {
        ctx.beginPath();
        mk.corners.forEach((pt, idx) => {
          const sx = pt[0] * drawScale + ox;
          const sy = pt[1] * drawScale + oy;
          if (idx === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        });
        ctx.closePath();
        ctx.stroke();
        const cx = (mk.corners[0][0] + mk.corners[2][0]) * 0.5 * drawScale + ox;
        const cy = (mk.corners[0][1] + mk.corners[2][1]) * 0.5 * drawScale + oy;
        ctx.fillStyle = 'rgba(15,23,42,0.75)';
        ctx.fillRect(cx - 12, cy - 8, 24, 16);
        ctx.fillStyle = '#34D399';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(mk.id), cx, cy);
      }
      ctx.restore();
    }

    // Visual Top/Bottom side classification & live PCB movement tracking on mat
    const activeSide = arActiveSide();
    let H_pcbToMat = arState.alignData[activeSide] || arState.alignData.top || arState.alignData.bottom;
    let H_pcbToCanvas = null;

    // Follow PCB if it moves across the ArUco mat
    if (!arState.alignWizard && arOptFollow?.checked && arState.lastHMatToImg && arState.lastHImgToMat && H_pcbToMat && CP_DATA?.pcb?.bbox) {
      if (!arState.pcbTracker && ar.cvEngine.createPcbTracker) {
        arState.pcbTracker = ar.cvEngine.createPcbTracker();
      }
      if (arState.pcbTracker) {
        try {
          const trackKey = `${arBoardFingerprint()}_${activeSide}`;
          const trk = arState.pcbTracker.update(
            arState.cv,
            frameInput,
            arState.lastHMatToImg,
            arState.lastHImgToMat,
            H_pcbToMat,
            CP_DATA.pcb.bbox,
            activeSide,
            arState.frameCounter,
            trackKey,
            frameGray ? { deferAdopt: true } : undefined
          );
          if (frameGray) trackerRan = true;
          if (trk && trk.H_pcbToMat) {
            H_pcbToMat = trk.H_pcbToMat;
            arState.alignData[activeSide] = H_pcbToMat;
            const nowSave = performance.now();
            if (nowSave - arState.lastFollowSaveTs > 1500) {
              arState.lastFollowSaveTs = nowSave;
              arSaveBoardAlignment();
            }
          }
        } catch (_) {}
      }
    }

    if (arState.lastHMatToImg && H_pcbToMat && CP_DATA?.pcb?.bbox) {
      const H_pcbToImg = ar.math.mul3x3(arState.lastHMatToImg, H_pcbToMat);
      H_pcbToCanvas = ar.math.mul3x3(H_imgToCanvas, H_pcbToImg);
      arState.lastHPcbToCanvas = H_pcbToCanvas;

      if (arState.sideMode === 'auto' && (!det || !det.sideHint) && arState.frameCounter % 20 === 0 && arState.refTopImgData && arState.refBotImgData) {
        try {
          const cls = ar.cvEngine.classifyBoardSide(
            arState.cv,
            frameInput,
            H_pcbToImg,
            CP_DATA.pcb.bbox,
            arState.refTopImgData,
            arState.refBotImgData
          );
          if (cls) {
            arState.sideConfidence = cls.confidence;
            if (cls.side === 'top') { arState.sideVotesTop = Math.min(5, arState.sideVotesTop + 1); arState.sideVotesBot = Math.max(0, arState.sideVotesBot - 1); }
            else { arState.sideVotesBot = Math.min(5, arState.sideVotesBot + 1); arState.sideVotesTop = Math.max(0, arState.sideVotesTop - 1); }
            if (arState.sideVotesTop >= 3) arState.detectedSide = 'top';
            else if (arState.sideVotesBot >= 3) arState.detectedSide = 'bottom';
          }
        } catch (_) {}
      }

      // Draw actual PCB board shape outline from fabrication layer (profile / edge.cuts)
      if (arOptOutline?.checked && !(arState.alignWizard && arState.alignWizard.mode === 'shape')) {
        const rings = arGetPcbShapeContours();
        ctx.save();
        ctx.strokeStyle = arActiveSide() === 'top' ? '#38BDF8' : '#FB923C';
        ctx.lineWidth = 2;
        ctx.setLineDash([6, 4]);
        for (const ring of rings) {
          if (!ring.pts || ring.pts.length < 2) continue;
          ctx.beginPath();
          let started = false;
          for (const p of ring.pts) {
            const sp = ar.math.projectPt(H_pcbToCanvas, p[0], p[1]);
            if (!sp) continue;
            if (!started) { ctx.moveTo(sp[0], sp[1]); started = true; }
            else ctx.lineTo(sp[0], sp[1]);
          }
          if (started) {
            if (!ring.open) ctx.closePath();
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // Draw SCH/PCB/3D cross-probe selection highlights!
      drawArProjectedSelection(ctx, H_pcbToCanvas, arActiveSide());
    } else {
      arState.lastHPcbToCanvas = null;
    }

    // Draw Live AR distance ruler overlay (in PCB mm when aligned, or ChArUco/ArUco mat mm fallback)
    if (rulerState.ar.active && rulerState.ar.p1) {
      let H_rulerToCanvas = null;
      if (rulerState.ar.frameKind === 'pcb' && H_pcbToCanvas) {
        H_rulerToCanvas = H_pcbToCanvas;
      } else if (rulerState.ar.frameKind === 'mat' && arState.lastHMatToImg && H_imgToCanvas) {
        H_rulerToCanvas = ar.math.mul3x3(H_imgToCanvas, arState.lastHMatToImg);
      } else if (H_pcbToCanvas) {
        H_rulerToCanvas = H_pcbToCanvas;
      } else if (arState.lastHMatToImg && H_imgToCanvas) {
        H_rulerToCanvas = ar.math.mul3x3(H_imgToCanvas, arState.lastHMatToImg);
      }
      if (H_rulerToCanvas) {
        const r = rulerState.ar;
        const proj = (x, y) => ar.math.projectPt(H_rulerToCanvas, x, y);
        if (r.p2) {
          const sP1 = proj(r.p1.x, r.p1.y);
          const sP2 = proj(r.p2.x, r.p2.y);
          const sCorner = proj(r.p2.x, r.p1.y);
          if (sP1 && sP2) {
            const dx = r.p2.x - r.p1.x;
            const dy = r.p2.y - r.p1.y;
            const dist = Math.hypot(dx, dy);
            drawSolidWorksMeasurement(ctx, cw, ch, {
              sP1,
              sP2,
              distMm: dist,
              darkBg: true,
              segments: [
                {
                  tag: 'dX:',
                  valMm: dx,
                  lineColor: '#EF4444',
                  badgeBg: '#DC2626',
                  a: sP1,
                  b: sCorner || sP1,
                  mid: sCorner ? [(sP1[0] + sCorner[0]) * 0.5, (sP1[1] + sCorner[1]) * 0.5] : sP1,
                },
                {
                  tag: 'dY:',
                  valMm: dy,
                  lineColor: '#22C55E',
                  badgeBg: '#15803D',
                  a: sCorner || sP1,
                  b: sP2,
                  mid: sCorner ? [(sCorner[0] + sP2[0]) * 0.5, (sCorner[1] + sP2[1]) * 0.5] : sP2,
                },
              ],
            });
          }
        } else if (r.hover) {
          const dx = r.hover.x - r.p1.x;
          const dy = r.hover.y - r.p1.y;
          const dist = Math.hypot(dx, dy);
          const ux = dist > 1e-6 ? dx / dist : 1;
          const uy = dist > 1e-6 ? dy / dist : 0;
          drawGraduatedRuler(
            ctx,
            cw,
            ch,
            (mm) => proj(r.p1.x + ux * mm, r.p1.y + uy * mm),
            dist,
            { dx, dy, dz: 0 },
            { is3d: false }
          );
        } else {
          const sP1 = proj(r.p1.x, r.p1.y);
          if (sP1) {
            ctx.save();
            ctx.beginPath();
            ctx.arc(sP1[0], sP1[1], 4.5, 0, Math.PI * 2);
            ctx.fillStyle = '#FFFFFF';
            ctx.fill();
            ctx.beginPath();
            ctx.arc(sP1[0], sP1[1], 3.2, 0, Math.PI * 2);
            ctx.fillStyle = '#111827';
            ctx.fill();
            ctx.restore();
          }
        }
      }
    }

    // Draw interactive "PCB shape" contour overlay during shape registration
    if (arState.alignWizard && arState.alignWizard.mode === 'shape' && arState.lastHMatToImg && CP_DATA?.pcb?.bbox) {
      const wiz = arState.alignWizard;
      if (Number.isFinite(wiz.centerMat?.[0]) && Number.isFinite(wiz.centerMat?.[1]) && Number.isFinite(wiz.scale) && Number.isFinite(wiz.angleRad)) {
      const H_shapeMat = ar.math.computePcbToMatFromPose(wiz.centerMat, wiz.scale, wiz.angleRad, CP_DATA.pcb.bbox, activeSide);
      if (H_shapeMat) {
        const H_shapeCanvas = ar.math.mul3x3(H_imgToCanvas, ar.math.mul3x3(arState.lastHMatToImg, H_shapeMat));
        const rings = arGetPcbShapeContours();
        ctx.save();
        ctx.strokeStyle = '#22D3EE';
        ctx.fillStyle = 'rgba(34, 211, 238, 0.14)';
        ctx.lineWidth = 2.4;
        for (const ring of rings) {
          if (!ring.pts || ring.pts.length < 2) continue;
          ctx.beginPath();
          let started = false;
          for (const p of ring.pts) {
            const sp = ar.math.projectPt(H_shapeCanvas, p[0], p[1]);
            if (!sp) continue;
            if (!started) { ctx.moveTo(sp[0], sp[1]); started = true; }
            else ctx.lineTo(sp[0], sp[1]);
          }
          if (started) {
            if (!ring.open) { ctx.closePath(); ctx.fill(); }
            ctx.stroke();
          }
        }
        const cPt = ar.math.projectPt(H_shapeCanvas, (CP_DATA.pcb.bbox[0] + CP_DATA.pcb.bbox[2]) * 0.5, (CP_DATA.pcb.bbox[1] + CP_DATA.pcb.bbox[3]) * 0.5);
        const tlCorner = ar.math.getPcbCorners(CP_DATA.pcb.bbox, activeSide)[0];
        const tlPt = ar.math.projectPt(H_shapeCanvas, tlCorner[0], tlCorner[1]);
        if (tlPt) {
          ctx.fillStyle = '#FACC15';
          ctx.strokeStyle = '#0F172A';
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(tlPt[0], tlPt[1], 5, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
        }
        if (cPt) {
          ctx.strokeStyle = '#22D3EE';
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(cPt[0] - 9, cPt[1]); ctx.lineTo(cPt[0] + 9, cPt[1]);
          ctx.moveTo(cPt[0], cPt[1] - 9); ctx.lineTo(cPt[0], cPt[1] + 9);
          ctx.stroke();
          const deg = Math.round(((wiz.angleRad * 180) / Math.PI) * 10) / 10;
          const lbl = `Scale ${(wiz.scale * 100).toFixed(1)}% · Rot ${deg.toFixed(1)}°`;
          ctx.font = 'bold 11px ui-monospace, monospace';
          const tw = ctx.measureText(lbl).width + 12;
          ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
          ctx.fillRect(cPt[0] - tw * 0.5, cPt[1] + 14, tw, 18);
          ctx.fillStyle = '#22D3EE';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(lbl, cPt[0], cPt[1] + 23);
        }
        ctx.restore();
      }
      }
    }

    // ChArUco corner detection & status when Calibration group is expanded
    if (arSecCalib && arSecCalib.open && arState.charucoCfg) {
      let chDet = null;
      try {
        chDet = ar.cvEngine.detectCharucoFrame(arState.cv, frameInput, arState.charucoCfg);
      } catch (_) {
        chDet = null;
      }
      arState.lastCharucoDet = chDet;
      const cCount = chDet?.charucoCorners?.length || 0;
      const cmCount = chDet?.markerCount || 0;
      if (cCount) {
        ctx.save();
        ctx.fillStyle = '#34D399';
        ctx.strokeStyle = '#FFFFFF';
        ctx.lineWidth = 1.5;
        for (const pt of chDet.charucoCorners) {
          ctx.beginPath();
          ctx.arc(pt[0] * drawScale + ox, pt[1] * drawScale + oy, 4.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
        }
        ctx.restore();
      }
      if (arCalibCaptureBtn) arCalibCaptureBtn.disabled = cCount < 6;
      if (arSetupPreviewHint && chDet) {
        let chState = 'waiting';
        if (cCount >= 6) {
          chState = 'ready';
          arSetupPreviewHint.textContent = `ChArUco ready (${chDet.cols}×${chDet.rows} ${chDet.dictionary}): ${cCount} corners, ${cmCount} markers. Click Capture Frame.`;
        } else if (cmCount > 0) {
          chState = 'markers';
          arSetupPreviewHint.textContent = `Found ${cmCount} ArUco markers and ${cCount} ChArUco corners (minimum 6 necessary). Show a ChArUco checkerboard (${chDet.cols}×${chDet.rows} ${chDet.dictionary}).`;
        } else {
          arSetupPreviewHint.textContent = `Live AR is active. Waiting for ChArUco ${chDet.cols}×${chDet.rows} (${chDet.dictionary}). Minimum 6 corners are necessary for Capture Frame.`;
        }
        if (arSetupModal?.classList.contains('open') && chState !== arState.lastCharucoState) {
          arState.lastCharucoState = chState;
          const chMsg = chState === 'ready'
            ? 'ChArUco board is ready. Click Capture Frame.'
            : chState === 'markers'
              ? 'ArUco markers found, but a minimum of 6 ChArUco corners are necessary.'
              : 'Waiting for ChArUco calibration board.';
          announceStatus(chMsg, { politeness: 'polite', dedupeKey: 'ar-calib-preview', minIntervalMs: 1500, skipIfSame: true });
        }
      }
    } else {
      arState.lastCharucoDet = null;
      if (arCalibCaptureBtn) arCalibCaptureBtn.disabled = true;
    }

    // Draw in-progress alignment wizard clicked points
    if (arState.alignWizard && arState.alignWizard.pointsImg?.length) {
      ctx.save();
      ctx.fillStyle = '#38BDF8';
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      arState.alignWizard.pointsImg.forEach((pt, i) => {
        const sx = pt[0] * drawScale + ox;
        const sy = pt[1] * drawScale + oy;
        ctx.beginPath();
        ctx.arc(sx, sy, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 11px ui-monospace, monospace';
        ctx.fillText(String(i + 1), sx + 9, sy - 6);
        ctx.fillStyle = '#38BDF8';
      });
      ctx.restore();
    }

    // FPS & HUD updates
    arState.frameCounter++;
    arState.fpsFrames++;
    const now = performance.now();
    if (now - arState.fpsLastTs >= 500) {
      arState.fpsVal = (arState.fpsFrames * 1000) / (now - arState.fpsLastTs);
      arState.fpsFrames = 0;
      arState.fpsLastTs = now;
      arUpdateToolbarVisuals();
    }

    const mCount = arState.lastMarkers.length;
    if (arHudMarkers) {
      arHudMarkers.textContent = `Markers: ${mCount}`;
      arHudMarkers.className = 'ar-hud-pill ' + (mCount >= 2 ? 'ok' : 'warn');
    }
    if (arSbMarkers) arSbMarkers.textContent = String(mCount);
    const sNow = arActiveSide();
    if (arHudSide) {
      arHudSide.textContent = `Side: ${sNow.toUpperCase()}${arState.sideMode === 'auto' ? ' (Auto)' : ''}`;
      arHudSide.className = 'ar-hud-pill ' + (sNow === 'top' ? 'side-top' : 'side-bot');
    }
    if (arSbDetectedSide) arSbDetectedSide.textContent = `${sNow.toUpperCase()}`;
    if (arHudAlign) {
      arHudAlign.textContent = H_pcbToMat ? 'PCB: Aligned' : 'PCB: Click Align in panel';
      arHudAlign.className = 'ar-hud-pill ' + (H_pcbToMat ? 'ok' : 'warn');
    }
    } finally {
      if (frameGray) {
        if (trackerRan && arState.pcbTracker?.adoptGray) {
          if (!arState.pcbTracker.adoptGray(frameGray)) {
            frameGray.delete();
          }
        } else {
          frameGray.delete();
        }
        frameGray = null;
      }
    }
  }

  // Bidirectional screen -> PCB mm unprojection & hit-testing (AR <-> SCH / PCB / 3D)
  function unprojectArScreenToBoard(clientX, clientY) {
    if (!arCanvas || !arState.lastHPcbToCanvas || !window.XprobeAR) return null;
    const rect = arCanvas.getBoundingClientRect();
    const sx = clientX - rect.left;
    const sy = clientY - rect.top;
    const inv = window.XprobeAR.math.inv3x3(arState.lastHPcbToCanvas);
    if (!inv) return null;
    const pt = window.XprobeAR.math.projectPt(inv, sx, sy);
    return pt ? { x: pt[0], y: pt[1], side: arActiveSide() } : null;
  }

  function arEstimateToleranceMm() {
    if (!arState.lastHPcbToCanvas || !CP_DATA?.pcb?.bbox || !window.XprobeAR) return 1.0;
    const inv = window.XprobeAR.math.inv3x3(arState.lastHPcbToCanvas);
    if (!inv) return 1.0;
    const rect = arCanvas.getBoundingClientRect();
    const cx = rect.width * 0.5, cy = rect.height * 0.5;
    const p0 = window.XprobeAR.math.projectPt(inv, cx, cy);
    const p1 = window.XprobeAR.math.projectPt(inv, cx + 12, cy);
    if (!p0 || !p1) return 1.0;
    return Math.max(0.35, Math.min(4.0, Math.hypot(p1[0] - p0[0], p1[1] - p0[1])));
  }

  function hitTestArBoard(px, py, activeSide, tol) {
    const pcb = CP_DATA?.pcb;
    if (!pcb || !pcb.bbox) return null;
    const [bxmin, bymin, bxmax, bymax] = pcb.bbox;
    if (px < bxmin - tol || px > bxmax + tol || py < bymin - tol || py > bymax + tol) return null;

    const nets = pcb.nets || [];
    const layers = pcb.layers || [];
    const prefRole = activeSide === 'bottom' ? 'bot-copper' : 'top-copper';
    const cuSideLayers = layers.filter(l => l.group === 'copper' && get3dLayerRole(l) === prefRole);
    const cuOrder = cuSideLayers.length ? cuSideLayers : layers.filter(l => l.group === 'copper');

    const findSideCompAt = (x, y) => {
      let best = null, bestArea = Infinity;
      for (const c of pcb.components || []) {
        const cSide = String(c.side || 'top').toLowerCase().startsWith('b') ? 'bottom' : 'top';
        if (cSide !== activeSide) continue;
        const bb = c.bbox;
        if (!bb || x < bb[0] - tol * 0.25 || x > bb[2] + tol * 0.25 || y < bb[1] - tol * 0.25 || y > bb[3] + tol * 0.25) continue;
        if (c.outline && c.outline.length >= 3 && !pointInPolygon(x, y, c.outline)) continue;
        const area = c._area !== undefined ? c._area : (bb[2] - bb[0]) * (bb[3] - bb[1]);
        if (area < bestArea) { bestArea = area; best = c; }
      }
      return best;
    };

    const queryPadInLayer = (lyr, wantVia, isDrill) => {
      const pads = lyr.pads;
      if (!pads || !pads.length) return null;
      const padSearch = tol * 0.45 + (lyr._maxPadR || 0.5);
      const [cx0, cy0, cx1, cy1] = getCellRange(px - padSearch, py - padSearch, px + padSearch, py + padSearch);
      const stampArr = lyr._padStamp;
      const sid = stampArr ? ++lyr._padStampId : 0;
      const testPad = (p) => {
        const isVia = isDrill || (p[7] === 1);
        if (wantVia ? !isVia : isVia) return null;
        const nidx = p[6];
        if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return null;
        const r = Math.max(p[3] || 0.2, p[4] || 0.2) * 0.5 + tol * 0.45;
        if (Math.hypot(px - p[0], py - p[1]) <= r) return p;
        return null;
      };
      if (lyr._padGrid && stampArr) {
        for (let cy = cy0; cy <= cy1; cy++) {
          const rowOff = cy * PCB_GRID_N;
          for (let cx = cx0; cx <= cx1; cx++) {
            const cell = lyr._padGrid[rowOff + cx];
            if (!cell) continue;
            for (let k = 0; k < cell.length; k++) {
              const idx = cell[k];
              if (stampArr[idx] === sid) continue;
              stampArr[idx] = sid;
              const hit = testPad(pads[idx]);
              if (hit) return hit;
            }
          }
        }
        for (let k = 0; k < (lyr._largePads?.length || 0); k++) {
          const idx = lyr._largePads[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          const hit = testPad(pads[idx]);
          if (hit) return hit;
        }
      } else {
        for (const p of pads) {
          const hit = testPad(p);
          if (hit) return hit;
        }
      }
      return null;
    };

    // 1. Direct component pins on active side
    let bestPin = null, bestPinD = Math.max(tol * 0.65, 0.35);
    if (state.pcbFilter.footprints || state.pcbFilter.pads) {
      for (const c of pcb.components || []) {
        const cSide = String(c.side || 'top').toLowerCase().startsWith('b') ? 'bottom' : 'top';
        if (cSide !== activeSide) continue;
        for (const pin of c.pins || []) {
          const d = Math.hypot(px - pin.x, py - pin.y);
          if (d < bestPinD) {
            bestPinD = d;
            bestPin = { comp: c, pin };
          }
        }
      }
    }
    if (bestPin) {
      const meta = resolvePinMeta(bestPin.comp.refdes, bestPin.pin.pin, bestPin.pin.net || '', '');
      return {
        type: 'pin',
        id: `${bestPin.comp.refdes}.${bestPin.pin.pin}`,
        ref: bestPin.comp.refdes,
        pin: bestPin.pin.pin,
        net: meta.net || bestPin.pin.net || '',
        hitKind: 'Pin',
      };
    }

    // 2. Vias / drills
    if (state.pcbFilter.vias) {
      for (const lyr of layers) {
        if (lyr.group !== 'drill') continue;
        const hp = queryPadInLayer(lyr, true, true);
        if (hp) return { type: 'net', id: nets[hp[6]], hitKind: 'Via' };
      }
    }

    // 3. Component pads on active side copper
    if (state.pcbFilter.pads) {
      for (const lyr of cuOrder) {
        const hp = queryPadInLayer(lyr, false, false);
        if (hp) {
          const nidx = hp[6];
          const compHit = state.pcbFilter.footprints ? findSideCompAt(px, py) : null;
          if (compHit) {
            let nearPin = null, bestPd = Math.max(Math.max(hp[3] || 0.3, hp[4] || 0.3) * 0.9, 0.5);
            for (const cp of compHit.pins || []) {
              const pd = Math.hypot(cp.x - hp[0], cp.y - hp[1]);
              if (pd < bestPd) { bestPd = pd; nearPin = cp; }
            }
            if (nearPin) {
              return {
                type: 'pin',
                id: `${compHit.refdes}.${nearPin.pin}`,
                ref: compHit.refdes,
                pin: nearPin.pin,
                net: nets[nidx],
                hitKind: 'Pin',
              };
            }
            return { type: 'comp', id: compHit.refdes, net: nets[nidx], hitKind: 'Pad' };
          }
          return { type: 'net', id: nets[nidx], hitKind: 'Pad' };
        }
      }
    }

    // 4. Component footprints on active side
    const compHit = state.pcbFilter.footprints ? findSideCompAt(px, py) : null;
    if (compHit) return { type: 'comp', id: compHit.refdes, hitKind: 'Footprint' };

    // 5. Tracks on active side copper
    if (state.pcbFilter.tracks) {
      for (const lyr of cuOrder) {
        if (!lyr.lines || !lyr.lines.length) continue;
        const lineSearch = tol * 0.55 + (lyr._maxLineHalfW || 0.25);
        const [cx0, cy0, cx1, cy1] = getCellRange(px - lineSearch, py - lineSearch, px + lineSearch, py + lineSearch);
        const stampArr = lyr._lineStamp;
        const sid = stampArr ? ++lyr._lineStampId : 0;
        const checkSeg = (seg) => {
          const nidx = seg[5];
          if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return false;
          return pointToSegDist(px, py, seg[0], seg[1], seg[2], seg[3]) <= (seg[4] || 0.15) * 0.5 + tol * 0.55;
        };
        if (lyr._lineGrid && stampArr) {
          for (let cy = cy0; cy <= cy1; cy++) {
            const rowOff = cy * PCB_GRID_N;
            for (let cx = cx0; cx <= cx1; cx++) {
              const cell = lyr._lineGrid[rowOff + cx];
              if (!cell) continue;
              for (let k = 0; k < cell.length; k++) {
                const idx = cell[k];
                if (stampArr[idx] === sid) continue;
                stampArr[idx] = sid;
                if (checkSeg(lyr.lines[idx])) return { type: 'net', id: nets[lyr.lines[idx][5]], hitKind: 'Track' };
              }
            }
          }
        }
      }
    }

    // 6. Zones on active side copper
    if (state.pcbFilter.zones) {
      for (const lyr of cuOrder) {
        if (!lyr.polys || !lyr.polys.length || !lyr._polyGrid || !lyr._polyStamp) continue;
        const [cx, cy] = getCellRange(px, py, px, py);
        const stampArr = lyr._polyStamp;
        const sid = ++lyr._polyStampId;
        const checkPoly = (poly) => {
          const nidx = poly.n;
          if (!nidx || !nets[nidx] || nets[nidx] === '$NONE$') return false;
          const bb = poly._bbox;
          if (bb && (px < bb[0] || px > bb[2] || py < bb[1] || py > bb[3])) return false;
          let inside = false;
          for (const contour of poly.c || []) {
            if (contour.pts && contour.pts.length >= 3 && pointInPolygon(px, py, contour.pts)) {
              inside = contour.i === 1 ? !inside : false;
            }
          }
          return inside;
        };
        const cell = lyr._polyGrid[cy * PCB_GRID_N + cx];
        if (cell) {
          for (let k = 0; k < cell.length; k++) {
            const idx = cell[k];
            if (stampArr[idx] === sid) continue;
            stampArr[idx] = sid;
            if (checkPoly(lyr.polys[idx])) return { type: 'net', id: nets[lyr.polys[idx].n], hitKind: 'Zone' };
          }
        }
        for (let k = 0; k < (lyr._largePolys?.length || 0); k++) {
          const idx = lyr._largePolys[k];
          if (stampArr[idx] === sid) continue;
          stampArr[idx] = sid;
          if (checkPoly(lyr.polys[idx])) return { type: 'net', id: nets[lyr.polys[idx].n], hitKind: 'Zone' };
        }
      }
    }

    return null;
  }

  // Alignment wizards (2-Corner, 4-Corner, Interactive PCB Shape)
  const ALIGN_LABELS_2 = ['1/2: Click visual Top-Left corner of physical PCB', '2/2: Click visual Top-Right corner of physical PCB'];
  const ALIGN_LABELS_4 = [
    '1/4: Click visual Top-Left corner of PCB',
    '2/4: Click visual Top-Right corner of PCB',
    '3/4: Click visual Bottom-Right corner of PCB',
    '4/4: Click visual Bottom-Left corner of PCB',
  ];

  function arScreenClientToMat(clientX, clientY) {
    if (!arCanvas || !arState.lastHImgToMat || !arState.lastHImgToCanvas || !window.XprobeAR) return null;
    const rect = arCanvas.getBoundingClientRect();
    const cx = clientX - rect.left;
    const cy = clientY - rect.top;
    const invCanvas = window.XprobeAR.math.inv3x3(arState.lastHImgToCanvas);
    if (!invCanvas) return null;
    const imgPt = window.XprobeAR.math.projectPt(invCanvas, cx, cy);
    if (!imgPt) return null;
    return window.XprobeAR.math.projectPt(arState.lastHImgToMat, imgPt[0], imgPt[1]);
  }

  function cancelArAlignWizard() {
    const hadWizard = Boolean(arState.alignWizard);
    arState.alignWizard = null;
    if (arAlignBanner) arAlignBanner.hidden = true;
    arSyncAlignModeButtons();
    if (hadWizard) {
      announceStatus('PCB alignment cancelled.', { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
    }
  }

  function commitArPcbToMat(H_pcbToMat, statusMsg) {
    if (!H_pcbToMat || !CP_DATA?.pcb?.bbox) return;
    const side = arActiveSide();
    arState.alignData[side] = H_pcbToMat;
    arSaveBoardAlignment();
    arResetTracker();
    arState.alignWizard = null;
    if (arAlignBanner) arAlignBanner.hidden = true;
    arSyncAlignModeButtons();
    if (statusMsg) {
      if (arFooterStatus) arFooterStatus.textContent = statusMsg;
      announceStatus(statusMsg, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
    }
  }

  function startArAlignWizard(mode) {
    if (arState.alignWizard && arState.alignWizard.mode === mode) {
      cancelArAlignWizard();
      return;
    }
    if (!CP_DATA?.pcb?.bbox) {
      const msg = 'Status: Load a PCB design before aligning';
      if (arFooterStatus) arFooterStatus.textContent = msg;
      announceStatus(msg, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
      return;
    }
    if (!arState.running || !arState.lastHImgToMat) {
      const msg = 'Status: Start Live AR and keep ArUco markers visible to align';
      if (arFooterStatus) arFooterStatus.textContent = msg;
      announceStatus(msg, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
      return;
    }
    arHideTooltip();
    const activeSide = arActiveSide();
    if (mode === 'shape') {
      const existingH = arState.alignData[activeSide] || arState.alignData.top || arState.alignData.bottom;
      let initPose = existingH ? window.XprobeAR.math.extractPoseFromPcbToMat(existingH, CP_DATA.pcb.bbox, activeSide) : null;
      if (!initPose) {
        const rect = arCanvas.getBoundingClientRect();
        const centerMat = arScreenClientToMat(rect.left + rect.width * 0.5, rect.top + rect.height * 0.5) || [
          (arState.arucoCfg?.cols || 6) * 14,
          (arState.arucoCfg?.rows || 4) * 14,
        ];
        initPose = { centerMat, scale: 1.0, angleRad: 0 };
      }
      arState.alignWizard = {
        mode: 'shape',
        centerMat: initPose.centerMat.slice(),
        scale: initPose.scale,
        angleRad: initPose.angleRad,
        activePtrs: new Map(),
        dragStartMat: null,
        dragBaseCenter: null,
        pinchPrev: null,
      };
      const promptText = 'Drag the contour onto the PCB. Scroll or pinch to scale (0.5%). Hold Shift and scroll, or twist with two fingers, to turn (0.5°).';
      if (arAlignPrompt) arAlignPrompt.textContent = promptText;
      if (arAlignBanner) arAlignBanner.hidden = false;
      announceStatus(promptText, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
      arSyncAlignModeButtons();
      return;
    }

    arState.alignWizard = { mode, pointsMat: [], pointsImg: [] };
    const promptText = mode === 2 ? ALIGN_LABELS_2[0] : ALIGN_LABELS_4[0];
    if (arAlignPrompt) arAlignPrompt.textContent = promptText;
    if (arAlignBanner) arAlignBanner.hidden = false;
    announceStatus(promptText, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
    arSyncAlignModeButtons();
  }

  if (arBtnAlign2) arBtnAlign2.addEventListener('click', () => startArAlignWizard(2));
  if (arBtnAlign4) arBtnAlign4.addEventListener('click', () => startArAlignWizard(4));
  if (arBtnAlignShape) arBtnAlignShape.addEventListener('click', () => startArAlignWizard('shape'));
  if (arAlignConfirm) arAlignConfirm.addEventListener('click', () => {
    if (!arState.alignWizard || arState.alignWizard.mode !== 'shape' || !CP_DATA?.pcb?.bbox || !window.XprobeAR) return;
    const wiz = arState.alignWizard;
    const H = window.XprobeAR.math.computePcbToMatFromPose(wiz.centerMat, wiz.scale, wiz.angleRad, CP_DATA.pcb.bbox, arActiveSide());
    commitArPcbToMat(H, 'Status: Registered PCB via interactive contour');
  });
  if (arAlignCancel) arAlignCancel.addEventListener('click', cancelArAlignWizard);
  if (arBtnAlignReset) arBtnAlignReset.addEventListener('click', () => {
    arState.alignData = { top: null, bottom: null };
    arSaveBoardAlignment();
    arResetTracker();
    cancelArAlignWizard();
  });
  if (arBtnRecheckSide) arBtnRecheckSide.addEventListener('click', () => {
    arState.sideVotesTop = 0;
    arState.sideVotesBot = 0;
    arState.frameCounter = 0;
  });

  if (arSideSeg) {
    arSideSeg.querySelectorAll('button[data-ar-side]').forEach((btn) => {
      btn.addEventListener('click', () => {
        arState.sideMode = btn.dataset.arSide;
        arSideSeg.querySelectorAll('button').forEach(b => b.classList.toggle('active', b === btn));
        arResetTracker();
        arUpdateToolbarVisuals();
      });
    });
  }

  // Canvas pointer handling (Registration wizards, Interactive contour, Cross-probe hover/click, Pan & Zoom)
  if (arCanvas) {
    const getPinchMetricsMat = (ptMap) => {
      const vals = Array.from(ptMap.values());
      if (vals.length < 2) return null;
      const m0 = arScreenClientToMat(vals[0].x, vals[0].y);
      const m1 = arScreenClientToMat(vals[1].x, vals[1].y);
      if (!m0 || !m1) return null;
      return {
        mid: [(m0[0] + m1[0]) * 0.5, (m0[1] + m1[1]) * 0.5],
        dist: Math.max(1e-3, Math.hypot(m1[0] - m0[0], m1[1] - m0[1])),
        ang: Math.atan2(m1[1] - m0[1], m1[0] - m0[0]),
      };
    };

    arCanvas.addEventListener('click', (e) => {
      if (arState.dragMoved) {
        arState.dragMoved = false;
        return;
      }
      if (!arState.running || !window.XprobeAR) return;

      // Corner-click alignment (2 or 4 corners)
      if (arState.alignWizard && (arState.alignWizard.mode === 2 || arState.alignWizard.mode === 4)) {
        if (!arState.lastHImgToMat || !arState.lastHImgToCanvas) return;
        const rect = arCanvas.getBoundingClientRect();
        const cx = e.clientX - rect.left;
        const cy = e.clientY - rect.top;
        const invCanvas = window.XprobeAR.math.inv3x3(arState.lastHImgToCanvas);
        if (!invCanvas) return;
        const imgPt = window.XprobeAR.math.projectPt(invCanvas, cx, cy);
        if (!imgPt) return;
        const matPt = window.XprobeAR.math.projectPt(arState.lastHImgToMat, imgPt[0], imgPt[1]);
        if (!matPt) return;

        const wiz = arState.alignWizard;
        wiz.pointsImg.push(imgPt);
        wiz.pointsMat.push(matPt);

        if (wiz.pointsMat.length < wiz.mode) {
          const nextPrompt = wiz.mode === 2 ? ALIGN_LABELS_2[wiz.pointsMat.length] : ALIGN_LABELS_4[wiz.pointsMat.length];
          if (arAlignPrompt) {
            arAlignPrompt.textContent = nextPrompt;
          }
          announceStatus(nextPrompt, { politeness: 'polite', dedupeKey: 'ar-align-prompt' });
          return;
        }

        const side = arActiveSide();
        const H = wiz.mode === 2
          ? window.XprobeAR.math.computePcbToMatFrom2Corners(wiz.pointsMat[0], wiz.pointsMat[1], CP_DATA.pcb.bbox, side)
          : window.XprobeAR.math.computePcbToMatFrom4Corners(wiz.pointsMat, CP_DATA.pcb.bbox, side);
        commitArPcbToMat(H, `Status: Aligned PCB via ${wiz.mode} corners`);
        return;
      }

      if (arState.alignWizard) return;

      // Live AR distance ruler point placement
      if (rulerState.ar.active) {
        let pt = null;
        let frameKind = 'pcb';
        if (arState.lastHPcbToCanvas) {
          const bp = unprojectArScreenToBoard(e.clientX, e.clientY);
          if (bp) pt = { x: bp.x, y: bp.y };
        } else if (arState.lastHImgToMat && arState.lastHImgToCanvas) {
          const mp = arScreenClientToMat(e.clientX, e.clientY);
          if (mp) { pt = { x: mp[0], y: mp[1] }; frameKind = 'mat'; }
        }
        if (pt) {
          if (!rulerState.ar.p1 || rulerState.ar.p2 || rulerState.ar.frameKind !== frameKind) {
            rulerState.ar.frameKind = frameKind;
            rulerState.ar.p1 = pt;
            rulerState.ar.p2 = null;
            rulerState.ar.hover = pt;
          } else {
            rulerState.ar.p2 = pt;
          }
        }
        return;
      }

      // Live AR -> SCH / PCB / 3D bidirectional cross-probe!
      if (!arState.lastHPcbToCanvas) return;
      const bp = unprojectArScreenToBoard(e.clientX, e.clientY);
      if (!bp) return;
      const hit = hitTestArBoard(bp.x, bp.y, bp.side, arEstimateToleranceMm());
      if (hit) {
        selectEntity(hit.type, hit.id, {
          ref: hit.ref,
          pin: hit.pin,
          net: hit.net,
          hitKind: hit.hitKind || '',
          jumpSchPage: true,
          multi: !!e.shiftKey,
        });
      } else if (!e.shiftKey) {
        clearSelection();
      }
    });

    arCanvas.addEventListener('pointerdown', (e) => {
      if (!arState.running) return;
      arState.dragMoved = false;

      if (arState.alignWizard) {
        const wiz = arState.alignWizard;
        if (wiz.mode === 'shape') {
          wiz.activePtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
          arCanvas.setPointerCapture?.(e.pointerId);
          if (wiz.activePtrs.size === 1) {
            wiz.dragStartMat = arScreenClientToMat(e.clientX, e.clientY);
            wiz.dragBaseCenter = wiz.centerMat.slice();
            wiz.pinchPrev = null;
          } else if (wiz.activePtrs.size >= 2) {
            wiz.dragStartMat = null;
            wiz.pinchPrev = getPinchMetricsMat(wiz.activePtrs);
          }
        }
        return;
      }

      arState.dragging = true;
      arState.dragStartX = e.clientX;
      arState.dragStartY = e.clientY;
      arState.dragPanX = arState.panX;
      arState.dragPanY = arState.panY;
      arCanvas.setPointerCapture?.(e.pointerId);
    });

    arCanvas.addEventListener('pointermove', (e) => {
      if (arState.alignWizard) {
        const wiz = arState.alignWizard;
        if (wiz.mode === 'shape') {
          if (!wiz.activePtrs.has(e.pointerId)) return;
          wiz.activePtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
          if (wiz.activePtrs.size === 1 && wiz.dragStartMat && wiz.dragBaseCenter) {
            const curMat = arScreenClientToMat(e.clientX, e.clientY);
            if (curMat) {
              wiz.centerMat = [
                wiz.dragBaseCenter[0] + (curMat[0] - wiz.dragStartMat[0]),
                wiz.dragBaseCenter[1] + (curMat[1] - wiz.dragStartMat[1]),
              ];
            }
          } else if (wiz.activePtrs.size >= 2) {
            const cur = getPinchMetricsMat(wiz.activePtrs);
            if (cur && wiz.pinchPrev) {
              wiz.centerMat = [
                wiz.centerMat[0] + (cur.mid[0] - wiz.pinchPrev.mid[0]),
                wiz.centerMat[1] + (cur.mid[1] - wiz.pinchPrev.mid[1]),
              ];
              wiz.scale = Math.max(0.25, Math.min(4.0, wiz.scale * (cur.dist / wiz.pinchPrev.dist)));
              const dAng = Math.atan2(Math.sin(cur.ang - wiz.pinchPrev.ang), Math.cos(cur.ang - wiz.pinchPrev.ang));
              wiz.angleRad += dAng;
              wiz.pinchPrev = cur;
            } else if (cur) {
              wiz.pinchPrev = cur;
            }
          }
        }
        return;
      }

      if (arState.dragging) {
        const dx = e.clientX - arState.dragStartX;
        const dy = e.clientY - arState.dragStartY;
        if (Math.hypot(dx, dy) > 5) {
          arState.dragMoved = true;
          arHideTooltip();
        }
        if (arState.dragMoved) {
          arState.panX = arState.dragPanX + dx;
          arState.panY = arState.dragPanY + dy;
        }
        return;
      }

      // Live AR ruler cursor tracking
      if (rulerState.ar.active) {
        arHideTooltip();
        arCanvas.style.cursor = 'crosshair';
        if (rulerState.ar.p1 && !rulerState.ar.p2 && arState.running) {
          if (rulerState.ar.frameKind === 'pcb' && arState.lastHPcbToCanvas) {
            const bp = unprojectArScreenToBoard(e.clientX, e.clientY);
            rulerState.ar.hover = bp ? { x: bp.x, y: bp.y } : null;
          } else if (rulerState.ar.frameKind === 'mat' && arState.lastHImgToMat && arState.lastHImgToCanvas) {
            const mp = arScreenClientToMat(e.clientX, e.clientY);
            rulerState.ar.hover = mp ? { x: mp[0], y: mp[1] } : null;
          }
        }
        return;
      }

      // Live hover tooltip for AR -> SCH/PCB/3D cross-probing
      if (!arState.running || !arState.lastHPcbToCanvas || !arTooltip) {
        arHideTooltip();
        arCanvas.style.cursor = arState.running ? 'grab' : '';
        return;
      }
      const bp = unprojectArScreenToBoard(e.clientX, e.clientY);
      const hit = bp ? hitTestArBoard(bp.x, bp.y, bp.side, arEstimateToleranceMm()) : null;
      arCanvas.style.cursor = hit ? 'pointer' : 'grab';
      if (hit) {
        const rect = arCanvas.getBoundingClientRect();
        const sub = hit.net ? ` (net: ${hit.net})` : '';
        const tag = hit.hitKind ? `${hit.hitKind}: ` : (hit.type === 'comp' ? 'Component: ' : 'Net: ');
        arTooltip.textContent = `${tag}${hit.id}${sub}`;
        arTooltip.style.left = `${Math.round(e.clientX - rect.left + 14)}px`;
        arTooltip.style.top = `${Math.round(e.clientY - rect.top + 14)}px`;
        arTooltip.style.display = 'block';
        arState.lastHoverAr = hit;
      } else {
        arHideTooltip();
      }
    });

    const endArPtr = (e) => {
      if (arState.alignWizard?.mode === 'shape') {
        const wiz = arState.alignWizard;
        wiz.activePtrs.delete(e.pointerId);
        if (wiz.activePtrs.size === 1) {
          const rem = Array.from(wiz.activePtrs.values())[0];
          wiz.dragStartMat = arScreenClientToMat(rem.x, rem.y);
          wiz.dragBaseCenter = wiz.centerMat.slice();
          wiz.pinchPrev = null;
        } else if (wiz.activePtrs.size === 0) {
          wiz.dragStartMat = null;
          wiz.pinchPrev = null;
        }
        return;
      }

      arState.dragging = false;
    };
    arCanvas.addEventListener('pointerup', endArPtr);
    arCanvas.addEventListener('pointercancel', endArPtr);
    arCanvas.addEventListener('pointerleave', arHideTooltip);

    arCanvas.addEventListener('wheel', (e) => {
      if (!arState.running) return;
      e.preventDefault();
      if (arState.alignWizard && arState.alignWizard.mode === 'shape') {
        const wiz = arState.alignWizard;
        const delta = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
        if (!delta) return;
        if (e.shiftKey) {
          const stepDeg = delta < 0 ? -0.5 : 0.5;
          wiz.angleRad += (stepDeg * Math.PI) / 180;
        } else {
          const stepScale = delta < 0 ? 0.005 : -0.005;
          wiz.scale = Math.max(0.25, Math.min(4.0, Math.round((wiz.scale + stepScale) * 1000) / 1000));
        }
        return;
      }
      const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
      arState.zoom = Math.max(0.5, Math.min(6, arState.zoom * factor));
      arUpdateToolbarVisuals();
    }, { passive: false });
  }

  if (arZoomInBtn) arZoomInBtn.addEventListener('click', () => {
    arState.zoom = Math.min(6, arState.zoom * 1.25);
    arUpdateToolbarVisuals();
  });
  if (arZoomOutBtn) arZoomOutBtn.addEventListener('click', () => {
    arState.zoom = Math.max(0.5, arState.zoom / 1.25);
    if (arState.zoom <= 1.02) { arState.panX = 0; arState.panY = 0; }
    arUpdateToolbarVisuals();
  });
  if (arFitBtn) arFitBtn.addEventListener('click', () => {
    arState.zoom = 1;
    arState.panX = 0;
    arState.panY = 0;
    arUpdateToolbarVisuals();
  });

  if (arFreezeBtn) {
    arFreezeBtn.addEventListener('click', () => {
      if (arState.running) stopLiveAr();
      else startLiveAr();
    });
  }
  if (arTorchBtn) {
    arTorchBtn.addEventListener('click', async () => {
      if (!arState.running) {
        await startLiveAr();
        if (arState.running) await arApplyTorchConstraint(true);
        return;
      }
      await arApplyTorchConstraint(!arState.torchOn);
    });
  }

  function toggleArSidebar(show) {
    if (!arSidebar || !arPanelToggle) return;
    const vis = typeof show === 'boolean' ? show : arSidebar.classList.contains('collapsed');
    arSidebar.classList.toggle('collapsed', !vis);
    if (arSbResizer) arSbResizer.hidden = !vis;
    syncPanelToggleIcon(arPanelToggle, arSidebar);
  }
  if (arPanelToggle) arPanelToggle.addEventListener('click', () => toggleArSidebar());
  if (arSbClose) arSbClose.addEventListener('click', () => toggleArSidebar(false));
  syncAllPanelToggleIcons();

  if (arPermClose) arPermClose.addEventListener('click', arHidePermCard);
  if (arPermRetry) {
    arPermRetry.addEventListener('click', () => {
      startLiveAr();
    });
  }
  if (arPermCopyUrl) {
    arPermCopyUrl.addEventListener('click', async () => {
      const url = `${location.origin}${location.pathname}`;
      try {
        if (navigator.clipboard?.writeText) {
          await navigator.clipboard.writeText(url);
        } else {
          const ta = document.createElement('textarea');
          ta.value = url;
          ta.style.position = 'fixed';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          ta.remove();
        }
        arPermCopyUrl.textContent = 'Copied!';
        setTimeout(() => { if (arPermCopyUrl) arPermCopyUrl.textContent = 'Copy Site URL'; }, 1800);
      } catch (_) {
        if (arFooterStatus) arFooterStatus.textContent = `Status: Open ${url} in Chrome`;
      }
    });
  }
  if (arPermReload) {
    arPermReload.addEventListener('click', async () => {
      try {
        if ('caches' in window) {
          const keys = await caches.keys();
          await Promise.all(keys.map((k) => caches.delete(k).catch(() => false)));
        }
        if (navigator.serviceWorker?.getRegistrations) {
          const regs = await navigator.serviceWorker.getRegistrations();
          await Promise.all(regs.map((r) => r.unregister().catch(() => false)));
        }
      } catch (_) {}
      location.reload();
    });
  }

  // ── Camera Selection, ChArUco Calibration & Target Generators Modal ──
  async function refreshCameraList() {
    if (!arSetupCamSelect || !navigator.mediaDevices?.enumerateDevices) return;
    const sessionToken = arState.sessionToken;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      if (sessionToken !== arState.sessionToken) return;
      const cams = devices.filter(d => d.kind === 'videoinput');
      const activeId = arState.stream?.getVideoTracks?.()[0]?.getSettings?.()?.deviceId || '';
      if (activeId) {
        arState.selectedDeviceId = activeId;
        arSetSavedCameraId(activeId);
      }
      arSetupCamSelect.innerHTML = '';
      if (!cams.length) {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = 'No cameras found';
        arSetupCamSelect.appendChild(opt);
        return;
      }
      if (!arState.selectedDeviceId) {
        const rearCam = cams.find(c => c.deviceId && /back|rear|environment/i.test(c.label || ''));
        if (rearCam) {
          arState.selectedDeviceId = rearCam.deviceId;
        }
      }
      cams.forEach((cam, idx) => {
        const opt = document.createElement('option');
        opt.value = cam.deviceId;
        opt.textContent = cam.label || `Camera ${idx + 1}`;
        if (cam.deviceId && cam.deviceId === arState.selectedDeviceId) opt.selected = true;
        arSetupCamSelect.appendChild(opt);
      });
      arUpdateCalibLabels();
    } catch (_) {}
  }

  function updateCalibSampleUI() {
    const n = arState.calibSamples.length;
    if (arCalibCount) arCalibCount.textContent = `${n} / 10`;
    if (arCalibComputeBtn) arCalibComputeBtn.disabled = n < 4;
  }

  function populateGeneratorSelects() {
    if (!window.XprobeAR || !arGenDict || !arGenPage) return;
    if (!arGenDict.options.length) {
      for (const d of window.XprobeAR.DICTIONARIES) {
        const opt = document.createElement('option');
        opt.value = d.id;
        opt.textContent = d.label;
        arGenDict.appendChild(opt);
      }
    }
    if (!arGenPage.options.length) {
      for (const [key, pg] of Object.entries(window.XprobeAR.PAGE_SIZES)) {
        const opt = document.createElement('option');
        opt.value = key;
        opt.textContent = pg.label;
        arGenPage.appendChild(opt);
      }
    }
  }

  function loadGenControlsFromState(boardType) {
    const t = boardType === 'charuco' ? 'charuco' : 'aruco';
    arState.genBoardType = t;
    const cfg = t === 'charuco' ? arState.charucoCfg : arState.arucoCfg;
    if (!cfg) return;
    const isCharuco = t === 'charuco';
    if (arGenType) {
      arGenType.querySelectorAll('button[data-board-type]').forEach((b) => {
        const active = b.dataset.boardType === t;
        b.classList.toggle('active', active);
        b.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    }
    if (arGenSquareRow) arGenSquareRow.hidden = !isCharuco;
    if (arGenSepRow) arGenSepRow.hidden = isCharuco;
    if (arGenExtrasGroup) arGenExtrasGroup.hidden = isCharuco;
    if (arGenCols) arGenCols.value = cfg.cols;
    if (arGenRows) arGenRows.value = cfg.rows;
    if (arGenSquare) arGenSquare.value = cfg.squareMm;
    if (arGenMarker) arGenMarker.value = cfg.markerMm;
    if (arGenSep) arGenSep.value = cfg.separationMm;
    if (arGenDict) arGenDict.value = cfg.dictionary;
    if (arGenStartId) arGenStartId.value = cfg.startId;
    if (arGenMargin) arGenMargin.value = cfg.marginMm;
    if (arGenPage) arGenPage.value = cfg.pageSize;
    if (arGenBorder) arGenBorder.value = cfg.borderBits;
    if (arGenIdPt) arGenIdPt.value = isCharuco ? 0 : cfg.idLabelPt;
    if (arGenCutMarks) arGenCutMarks.checked = isCharuco ? false : Boolean(cfg.cutMarks);
  }

  function readGenControlsIntoState() {
    const boardType = arState.genBoardType === 'charuco' ? 'charuco' : 'aruco';
    const isCharuco = boardType === 'charuco';
    const cfg = {
      boardType,
      cols: Number(arGenCols?.value) || 6,
      rows: Number(arGenRows?.value) || 4,
      squareMm: Number(arGenSquare?.value) || 28,
      markerMm: Number(arGenMarker?.value) || 22,
      separationMm: Number(arGenSep?.value) || 6,
      dictionary: arGenDict?.value || 'DICT_5X5_100',
      startId: Number(arGenStartId?.value) || 0,
      marginMm: (arGenMargin && arGenMargin.value !== '') ? Number(arGenMargin.value) : 13,
      pageSize: arGenPage?.value || 'A4-L',
      borderBits: Number(arGenBorder?.value) || 1,
      idLabelPt: isCharuco ? 0 : (Number(arGenIdPt?.value) || 0),
      cutMarks: isCharuco ? false : Boolean(arGenCutMarks?.checked),
    };
    if (boardType === 'charuco') {
      arState.charucoCfg = cfg;
      arSafeJsonSet(AR_LS_CHARUCO_CFG, cfg);
    } else {
      arState.arucoCfg = cfg;
      arSafeJsonSet(AR_LS_ARUCO_CFG, cfg);
    }
    return cfg;
  }

  async function renderGeneratorPreview() {
    if (!arGenCanvas) return;
    try {
      const cv = await arEnsureCv();
      populateGeneratorSelects();
      const cfg = readGenControlsIntoState();
      const stageRect = arGenStage?.getBoundingClientRect();
      const maxW = Math.max(260, (stageRect?.width || 540) - 32);
      const maxH = Math.max(220, (stageRect?.height || 380) - 32);
      const layout = window.XprobeAR.targets.renderTargetToCanvas(arGenCanvas, cv, cfg, {
        mode: arState.genPreviewMode,
        maxW,
        maxH,
      });
      if (arGenStage) arGenStage.classList.toggle('actual-mode', arState.genPreviewMode === 'actual');
      if (arGenDims) {
        arGenDims.textContent = `Board: ${layout.boardWMm.toFixed(1)} × ${layout.boardHMm.toFixed(1)} mm · ${layout.markerCount} markers (IDs ${layout.cfg.startId}–${layout.cfg.startId + layout.markerCount - 1})`;
      }
      if (arGenStatus) {
        if (layout.idOverflow) {
          const warnMsg = `Start ID + markers exceeds ${layout.dictMeta.maxIds} IDs in ${layout.cfg.dictionary}!`;
          arGenStatus.innerHTML = `<span class="ar-gen-warn">${escHtml(warnMsg)}</span>`;
          arState.lastGenHadWarn = true;
          announceStatus(warnMsg, { politeness: 'assertive', dedupeKey: 'ar-gen-status', minIntervalMs: 500, debounce: true });
        } else if (!layout.fitsPage) {
          const warnMsg = `Board exceeds printable area (${layout.page.wMm}×${layout.page.hMm} mm with ${layout.cfg.marginMm} mm margin).`;
          arGenStatus.innerHTML = `<span class="ar-gen-warn">${escHtml(warnMsg)}</span>`;
          arState.lastGenHadWarn = true;
          announceStatus(warnMsg, { politeness: 'assertive', dedupeKey: 'ar-gen-status', minIntervalMs: 500, debounce: true });
        } else {
          const okMsg = 'Print at 100% scale (Actual Size / No Scaling) on white matte paper.';
          arGenStatus.textContent = okMsg;
          if (arState.lastGenHadWarn) {
            arState.lastGenHadWarn = false;
            announceStatus(`Board fits printable area. ${okMsg}`, { politeness: 'polite', dedupeKey: 'ar-gen-status', minIntervalMs: 500, debounce: true });
          }
        }
      }
    } catch (err) {
      const errMsg = `Generator error: ${err.message || err}`;
      if (arGenStatus) arGenStatus.textContent = errMsg;
      arState.lastGenHadWarn = true;
      announceStatus(errMsg, { politeness: 'assertive', dedupeKey: 'ar-gen-status', minIntervalMs: 500, debounce: true });
    }
  }

  async function openArSetupModal(opts = {}) {
    if (!arSetupModal) return;
    const mm = window.__XPROBE_MODAL_MANAGER__;
    if (mm) {
      mm.open(arSetupModal, {
        trigger: opts.trigger !== undefined ? opts.trigger : arSetupBtn,
        fallbackTrigger: [arSetupBtn, document.getElementById('gem-view-ar'), document.getElementById('gem-topbar-mode-btn')],
        onClose: closeArSetupModal,
      });
    } else {
      arSetupModal.classList.add('open');
    }
    try {
      await arEnsureEngineScript();
      if (!arState.arucoCfg) arState.arucoCfg = arSafeJsonGet(AR_LS_ARUCO_CFG, window.XprobeAR.DEFAULT_ARUCO_CFG);
      if (!arState.charucoCfg) arState.charucoCfg = arSafeJsonGet(AR_LS_CHARUCO_CFG, window.XprobeAR.DEFAULT_CHARUCO_CFG);
      populateGeneratorSelects();
      loadGenControlsFromState(arState.genBoardType || 'aruco');
    } catch (_) {}
    renderGeneratorPreview();
  }

  function closeArSetupModal(opts = {}) {
    if (!arSetupModal) return;
    const mm = window.__XPROBE_MODAL_MANAGER__;
    if (mm) mm.close(arSetupModal, opts);
    else arSetupModal.classList.remove('open');
  }

  if (arSetupBtn) arSetupBtn.addEventListener('click', () => openArSetupModal({ trigger: arSetupBtn }));
  if (arSetupClose) arSetupClose.addEventListener('click', () => closeArSetupModal());
  if (arSetupModal) {
    arSetupModal.addEventListener('click', (e) => { if (e.target === arSetupModal) closeArSetupModal(); });
  }
  if (arSetupCamRefresh) arSetupCamRefresh.addEventListener('click', refreshCameraList);
  if (arSetupCamSelect) {
    arSetupCamSelect.addEventListener('change', () => {
      arState.selectedDeviceId = arSetupCamSelect.value;
      arSetSavedCameraId(arState.selectedDeviceId);
      arUpdateCalibLabels();
      if (arState.running) {
        stopLiveAr();
        startLiveAr();
      }
    });
  }
  if (arCalibCaptureBtn) {
    arCalibCaptureBtn.addEventListener('click', () => {
      if (!arState.lastCharucoDet || arState.lastCharucoDet.charucoCorners.length < 6) return;
      arState.calibSamples.push({
        charucoCorners: arState.lastCharucoDet.charucoCorners.map(p => [p[0], p[1]]),
        charucoIds: arState.lastCharucoDet.charucoIds.slice(),
        width: arState.procCanvas?.width || 0,
        height: arState.procCanvas?.height || 0,
      });
      updateCalibSampleUI();
      const captureMsg = `Captured frame #${arState.calibSamples.length} (${arState.lastCharucoDet.charucoCorners.length} ChArUco corners). Tilt board for next sample.`;
      if (arSetupPreviewHint) arSetupPreviewHint.textContent = captureMsg;
      announceStatus(`Captured frame ${arState.calibSamples.length} of 10 (${arState.lastCharucoDet.charucoCorners.length} ChArUco corners). Tilt board for next sample.`, { politeness: 'polite', dedupeKey: 'ar-calib-capture' });
    });
  }
  if (arCalibClearBtn) {
    arCalibClearBtn.addEventListener('click', () => {
      arState.calibSamples = [];
      updateCalibSampleUI();
      announceStatus('Cleared captured calibration frames. 0 of 10.', { politeness: 'polite', dedupeKey: 'ar-calib-capture' });
    });
  }
  if (arCalibResetSavedBtn) {
    arCalibResetSavedBtn.addEventListener('click', () => {
      arSaveCalib(arState.selectedDeviceId, null);
    });
  }
  if (arCalibComputeBtn) {
    arCalibComputeBtn.addEventListener('click', async () => {
      try {
        const cv = await arEnsureCv();
        let sizedSample = null;
        for (let i = arState.calibSamples.length - 1; i >= 0; i--) {
          const s = arState.calibSamples[i];
          if (s && s.width > 0 && s.height > 0) { sizedSample = s; break; }
        }
        const w = sizedSample?.width || arState.procCanvas.width || 640;
        const h = sizedSample?.height || arState.procCanvas.height || 480;
        const res = window.XprobeAR.cvEngine.calibrateCameraFromCharuco(cv, arState.calibSamples, w, h, arState.charucoCfg);
        arSaveCalib(arState.selectedDeviceId, res);
        arState.calibSamples = [];
        updateCalibSampleUI();
        const sum = arGetCalibSummary(res);
        if (arSetupPreviewHint) {
          arSetupPreviewHint.textContent = sum
            ? `Calibration saved (${sum.grade} — ${res.rms} px across ${res.sampleCount} frames). ${sum.short}`
            : `Calibration saved! RMS reprojection error: ${res.rms} px across ${res.sampleCount} frames.`;
        }
      } catch (err) {
        const errMsg = `Calibration failed: ${err.message || err}`;
        if (arSetupPreviewHint) arSetupPreviewHint.textContent = errMsg;
        announceStatus(errMsg, { politeness: 'assertive', dedupeKey: 'ar-calib-error' });
      }
    });
  }

  if (arGenType) {
    arGenType.querySelectorAll('button[data-board-type]').forEach((btn) => {
      btn.addEventListener('click', () => {
        loadGenControlsFromState(btn.dataset.boardType);
        renderGeneratorPreview();
      });
    });
  }
  if (arGenResetDefaults) {
    arGenResetDefaults.addEventListener('click', () => {
      if (!window.XprobeAR) return;
      const t = arState.genBoardType === 'charuco' ? 'charuco' : 'aruco';
      if (t === 'charuco') {
        arState.charucoCfg = Object.assign({}, window.XprobeAR.DEFAULT_CHARUCO_CFG);
        arSafeJsonSet(AR_LS_CHARUCO_CFG, arState.charucoCfg);
      } else {
        arState.arucoCfg = Object.assign({}, window.XprobeAR.DEFAULT_ARUCO_CFG);
        arSafeJsonSet(AR_LS_ARUCO_CFG, arState.arucoCfg);
      }
      loadGenControlsFromState(t);
      renderGeneratorPreview();
    });
  }
  [arGenCols, arGenRows, arGenSquare, arGenMarker, arGenSep, arGenDict, arGenStartId, arGenMargin, arGenPage, arGenBorder, arGenIdPt, arGenCutMarks].forEach((el) => {
    if (!el) return;
    el.addEventListener('input', () => renderGeneratorPreview());
    el.addEventListener('change', () => renderGeneratorPreview());
  });
  if (arGenPreviewModeSeg) {
    arGenPreviewModeSeg.querySelectorAll('button[data-preview-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        arState.genPreviewMode = btn.dataset.previewMode;
        arGenPreviewModeSeg.querySelectorAll('button').forEach(b => b.classList.toggle('active', b === btn));
        renderGeneratorPreview();
      });
    });
  }
  if (arGenSavePdfBtn) {
    arGenSavePdfBtn.addEventListener('click', async () => {
      try {
        const cv = await arEnsureCv();
        const cfg = readGenControlsIntoState();
        const { blob, filename } = window.XprobeAR.targets.exportTargetPdfBlob(cv, cfg);
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
      } catch (err) {
        const errMsg = `PDF export error: ${err.message || err}`;
        if (arGenStatus) arGenStatus.textContent = errMsg;
        announceStatus(errMsg, { politeness: 'assertive', dedupeKey: 'ar-gen-pdf-error', minIntervalMs: 500 });
      }
    });
  }

  function onArMountedChange(mounted) {
    arMountedFlag = Boolean(mounted);
    arState.mounted = arMountedFlag;
    if (!arState.mounted) {
      stopLiveAr();
      closeArSetupModal();
    } else {
      arEnsureBoardRefs();
      arSyncCanvasSize();
      refreshCameraList();
      arUpdateCalibLabels();
      updateCalibSampleUI();
      arUpdateToolbarVisuals();
      syncArSelection();
    }
  }
  window.addEventListener('pagehide', () => { stopLiveAr(); });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden' && (arState.running || arState.stream)) {
      stopLiveAr();
      if (arFooterStatus) {
        arFooterStatus.textContent = AR_PAUSED_HIDDEN_STATUS;
      }
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && arState.alignWizard) {
      e.preventDefault();
      cancelArAlignWizard();
      return;
    }
    if (e.key === 'Enter' && arState.alignWizard?.mode === 'shape' && CP_DATA?.pcb?.bbox && window.XprobeAR) {
      e.preventDefault();
      const wiz = arState.alignWizard;
      const H = window.XprobeAR.math.computePcbToMatFromPose(wiz.centerMat, wiz.scale, wiz.angleRad, CP_DATA.pcb.bbox, arActiveSide());
      commitArPcbToMat(H, 'Status: Registered PCB via interactive contour');
    }
  });

  // Floating unclipped info tooltips for Target Generator (avoids modal/scroll clipping)
  const arFloatingTip = document.createElement('div');
  arFloatingTip.className = 'ar-floating-tip';
  arFloatingTip.setAttribute('role', 'tooltip');
  arFloatingTip.hidden = true;
  document.body.appendChild(arFloatingTip);

  function showArInfoTip(el) {
    const txt = el?.getAttribute('data-tip');
    if (!txt) return;
    arFloatingTip.textContent = txt;
    arFloatingTip.hidden = false;
    const r = el.getBoundingClientRect();
    const tr = arFloatingTip.getBoundingClientRect();
    let left = r.left + r.width * 0.5 - tr.width * 0.5;
    left = Math.max(12, Math.min(window.innerWidth - tr.width - 12, left));
    let top = r.top - tr.height - 8;
    if (top < 12) top = r.bottom + 8;
    arFloatingTip.style.left = `${Math.round(left)}px`;
    arFloatingTip.style.top = `${Math.round(top)}px`;
  }
  function hideArInfoTip() { arFloatingTip.hidden = true; }

  if (arSetupModal) {
    arSetupModal.querySelectorAll('.ar-info-tip').forEach((tip) => {
      tip.setAttribute('tabindex', '0');
      tip.addEventListener('mouseenter', () => showArInfoTip(tip));
      tip.addEventListener('mouseleave', hideArInfoTip);
      tip.addEventListener('focus', () => showArInfoTip(tip));
      tip.addEventListener('blur', hideArInfoTip);
    });
  }
  arSyncAlignModeButtons();
  arUpdateToolbarVisuals();

  if (schPrevPageBtn) schPrevPageBtn.addEventListener('click', () => stepSchematicPage(-1));
  if (schNextPageBtn) schNextPageBtn.addEventListener('click', () => stepSchematicPage(1));
  if (pcbPrevLayerBtn) pcbPrevLayerBtn.addEventListener('click', () => stepPcbLayer(-1));
  if (pcbNextLayerBtn) pcbNextLayerBtn.addEventListener('click', () => stepPcbLayer(1));
  updateSchPageNavButtons();
  updatePcbLayerNavButtons();

  document.getElementById('cp-sch-zoom-in').addEventListener('click', () => {
    const r = schVp.getBoundingClientRect();
    const mx = r.width * 0.5, my = r.height * 0.5;
    state.schCam.x = mx - (mx - state.schCam.x) * 1.25;
    state.schCam.y = my - (my - state.schCam.y) * 1.25;
    state.schCam.scale *= 1.25;
    updateFooters();
    renderSchematic();
  });
  document.getElementById('cp-sch-zoom-out').addEventListener('click', () => {
    const r = schVp.getBoundingClientRect();
    const mx = r.width * 0.5, my = r.height * 0.5;
    state.schCam.x = mx - (mx - state.schCam.x) / 1.25;
    state.schCam.y = my - (my - state.schCam.y) / 1.25;
    state.schCam.scale /= 1.25;
    updateFooters();
    renderSchematic();
  });
  document.getElementById('cp-sch-fit').addEventListener('click', () => { fitSchematic(); renderSchematic(); });

  if (arRulerBtn) {
    arRulerBtn.addEventListener('click', () => toggleRuler('ar'));
  }
  document.getElementById('cp-pcb-ruler')?.addEventListener('click', () => toggleRuler('pcb'));
  syncRulerButtons();

  document.getElementById('cp-pcb-zoom-in').addEventListener('click', () => {
    const r = pcbVp.getBoundingClientRect();
    const mx = r.width * 0.5, my = r.height * 0.5;
    state.pcbCam.x = mx - (mx - state.pcbCam.x) * 1.3;
    state.pcbCam.y = my - (my - state.pcbCam.y) * 1.3;
    state.pcbCam.scale *= 1.3;
    updateFooters();
    renderPcb();
  });
  document.getElementById('cp-pcb-zoom-out').addEventListener('click', () => {
    const r = pcbVp.getBoundingClientRect();
    const mx = r.width * 0.5, my = r.height * 0.5;
    state.pcbCam.x = mx - (mx - state.pcbCam.x) / 1.3;
    state.pcbCam.y = my - (my - state.pcbCam.y) / 1.3;
    state.pcbCam.scale /= 1.3;
    updateFooters();
    renderPcb();
  });
  document.getElementById('cp-pcb-fit').addEventListener('click', () => { fitPcb(); renderPcb(); });

  // Accessible split-pane divider (vertical split supports drag, keyboard, click-to-cycle, and step buttons)
  const splitter = document.getElementById('cp-splitter');
  const splitEl = document.getElementById('cp-split');
  const leftPane = document.getElementById('cp-pane-left');
  const mainSplitterCtrl = initAccessibleSplitter({
    handle: splitter,
    ariaLabel: 'Resize split workspace panes',
    ariaControls: 'cp-pane-left cp-pane-right',
    decreaseLabel: 'Decrease left pane width',
    increaseLabel: 'Increase left pane width',
    step: 5,
    largeStep: 10,
    presetTolerance: 1,
    isDisabled: () => splitEl?.getAttribute('data-split-dir') === 'horizontal',
    getBounds: () => ({ min: 20, max: 80, defaultValue: 50 }),
    getValue: () => {
      const m = (leftPane?.style?.flex || '').match(/(\d+(?:\.\d+)?)%/);
      if (m) return parseFloat(m[1]);
      const splitRect = splitEl?.getBoundingClientRect();
      const leftRect = leftPane?.getBoundingClientRect();
      if (splitRect && splitRect.width > 0 && leftRect && leftRect.width > 0) {
        return (leftRect.width / splitRect.width) * 100;
      }
      return 50;
    },
    setValue: (pct, { fromDrag }) => {
      const val = fromDrag ? Number(pct.toFixed(1)) : Math.round(pct);
      if (leftPane) leftPane.style.flex = `0 0 ${fromDrag ? val.toFixed(1) : val}%`;
      return val;
    },
    valueFromPointer: (e) => {
      const rect = splitEl.getBoundingClientRect();
      return ((e.clientX - rect.left) / Math.max(rect.width, 1)) * 100;
    },
    getPresets: () => [30, 50, 70],
    formatValueText: (val) => `${val} percent`,
    onDragStart: () => {
      if (leftPane) leftPane.classList.add('resizing');
    },
    onDragEnd: () => {
      if (leftPane) leftPane.classList.remove('resizing');
    },
  });
  if (leftPane) {
    leftPane.addEventListener('transitionend', e => {
      if (e.target === leftPane && e.propertyName === 'flex-basis') {
        resizeCanvases();
        renderAll();
      }
    });
  }

  function syncTabState() {
    const isActive = panel.classList.contains('active');
    document.body.classList.toggle('cp-fullwidth', isActive);
    if (!isActive) return;
    updateMastheadHeight();
    if (!initialized) {
      initialized = true;
      loadData(false);
    } else {
      resizeCanvases();
      renderAll();
    }
  }

  const obs = new MutationObserver(() => requestAnimationFrame(syncTabState));
  obs.observe(panel, { attributes: true, attributeFilter: ['class'] });

  window.addEventListener('resize', () => {
    if (panel.classList.contains('active')) {
      updateMastheadHeight();
      resizeCanvases();
      if (!initialized) {
        initialized = true;
        loadData(false);
      } else {
        scheduleRenderAll();
      }
    }
  });

  function openCrossProbePage(pageNum) {
    const targetNum = Number(pageNum) || 1;
    pendingPageNum = targetNum;
    state.hierExpanded = true;
    if (typeof activateTab === 'function') activateTab('cross-probe');
    if (CP_DATA && CP_DATA.schematic && Array.isArray(CP_DATA.schematic.pages)) {
      const idx = CP_DATA.schematic.pages.findIndex(p => Number(p.page) === targetNum);
      if (idx >= 0) {
        pendingPageNum = null;
        loadSchematicPage(idx);
      }
    }
  }
  window.jumpToSchematicPage = openCrossProbePage;
  window.openSchemLightbox = openCrossProbePage;

  window.__CP_API__ = {
    getData: () => CP_DATA,
    getCapabilities: () => getDataCapabilities(CP_DATA),
    setPcbTab: (tabName) => setPcbAppTab(tabName),
    getSelection: () => state.selection.slice(),
    selectEntity: (type, id, opts) => selectEntity(type, id, opts),
    focusSelectionOnPcb: () => focusSelectionOnPcb(),
    focusSelectionOnSch: () => focusSelectionOnSch(),
    fitSch: () => {
      resizeCanvases();
      fitSchematic();
      updateFooters();
      renderSchematic();
    },
    fitPcb: () => {
      resizeCanvases();
      fitPcb();
      updateFooters();
      renderPcb();
    },
    fit3d: () => {
      resize3dCanvas();
      fit3dCamera(false);
    },
    resize3d: () => {
      resize3dCanvas();
      request3dRender();
    },
    syncPanelIcons: () => {
      syncAllPanelToggleIcons();
    },
    syncMainSplitter: (dir, valueOverride) => {
      if (!mainSplitterCtrl) return;
      mainSplitterCtrl.syncDisabledState(dir === 'horizontal');
      mainSplitterCtrl.syncAria(typeof valueOverride === 'number' ? valueOverride : undefined);
    },
    onArMountedChange: (mounted) => {
      onArMountedChange(mounted);
    },
    on3dMounted: () => {
      if (!is3dViewMounted()) return;
      if (v3d.pendingInit) {
        resize3dCanvas();
        return;
      }
      if (v3d.selectionUiDirty || v3d.compListDirty || v3d.netsListDirty) {
        sync3dSelection(false);
      }
    },
    stopLiveAr: () => {
      stopLiveAr();
    },
    unprojectArScreenToBoard: (clientX, clientY) => unprojectArScreenToBoard(clientX, clientY),
    fitAll: () => {
      const caps = getDataCapabilities(CP_DATA);
      resizeCanvases();
      if (caps.hasSch) fitSchematic();
      if (caps.hasPcb) fitPcb();
      if (caps.has3d) { resize3dCanvas(); fit3dCamera(false); }
      updateFooters();
      renderAll();
    },
    resizeAndRender: () => {
      resizeCanvases();
      resize3dCanvas();
      renderAll();
    },
    loadDataset: (newData) => {
      if (!newData) return;
      releaseOverviewCanvases();
      revokeActiveObjectUrls();
      CP_DATA = newData;
      state.selection = [];
      state.hoverSch = null;
      state.hoverPcb = null;
      state.imgCache = new Map();
      state.activeImg = null;
      state.layerVis = Object.create(null);
      state.hiddenNets = new Set();
      state.hiddenClasses = new Set();
      invalidatePcbCache();
      lastSchFooterHtml = '';
      lastPcbFooterHtml = '';
      pendingPageNum = null;
      pendingFocusSch = false;
      initialized = true;
      setupFromData();
      upload3dModel(CP_DATA.model3d || null);
      arState.refBoardKey = '';
      arCompListDirty = true;
      window.XprobeAR?.cvEngine?.clearBoardRefCache?.();
      if (arState.mounted) arEnsureBoardRefs();
      syncArSelection();
    },
    clearArCalibCache: () => {
      arState.calibCache.clear();
    },
    clearArSettingsState: () => {
      arState.sessionToken += 1;
      arState.selectedDeviceId = '';
      arState.calibCache.clear();
      arState.alignData = { top: null, bottom: null };
      arState.calibSamples = [];
      arState.arucoCfg = window.XprobeAR ? Object.assign({}, window.XprobeAR.DEFAULT_ARUCO_CFG) : null;
      arState.charucoCfg = window.XprobeAR ? Object.assign({}, window.XprobeAR.DEFAULT_CHARUCO_CFG) : null;
      if (arSetupCamSelect) arSetupCamSelect.value = '';
      if (typeof updateCalibSampleUI === 'function') updateCalibSampleUI();
      arUpdateCalibLabels();
    },
    clearDataset: () => {
      releaseOverviewCanvases();
      revokeActiveObjectUrls();
      CP_DATA = null;
      window.__CROSSPROBE_DATA__ = null;
      arState.alignData = { top: null, bottom: null };
      arState.refTopImgData = null;
      arState.refBotImgData = null;
      arState.refBoardKey = '';
      window.XprobeAR?.cvEngine?.clearBoardRefCache?.();
      arResetTracker();
      upload3dModel(null);
      compByRef = Object.create(null);
      netNameToIdx = Object.create(null);
      layerByName = Object.create(null);
      virtualByName = Object.create(null);
      netClassArr = [];
      netVisMask = new Uint8Array(0);
      compGrid = null;
      largeComps = [];
      compStamp = new Uint32Array(0);
      state.selection = [];
      state.hoverSch = null;
      state.hoverPcb = null;
      state.imgCache = new Map();
      state.activeImg = null;
      state.layerVis = Object.create(null);
      state.hiddenNets = new Set();
      state.hiddenClasses = new Set();
      invalidatePcbCache();
      lastSchFooterHtml = '';
      lastPcbFooterHtml = '';
      kcLayersList.innerHTML = '';
      kcObjectsList.innerHTML = '';
      if (kcCompList) kcCompList.innerHTML = '';
      kcNetsList.innerHTML = '';
      kcNetClasses.innerHTML = '';
      if (arCompList) arCompList.innerHTML = '';
      if (arNetsList) arNetsList.innerHTML = '';
      lastArPropsPayload = null;
      arPropsDirty = false;
      arNetsDirty = false;
      arCompListDirty = true;
      arState.selectionUiDirty = false;
      v3d.selectionUiDirty = false;
      v3d.compListDirty = true;
      v3d.netsListDirty = true;
      schHierarchy.innerHTML = '';
      const emptyMsg = '<div class="cp-empty-state">No design files loaded.<br/>Open <strong>Add new files</strong> to drop or select VisECAD (<code>.ccz</code>) or Generic (SCH PDF, Fabrication output file, BOM, Netlist) files.</div>';
      schPropsType.textContent = 'Schematic Sheet';
      schProps.innerHTML = emptyMsg;
      if (pcbPropsType) pcbPropsType.textContent = 'Board Info';
      if (pcbProps) pcbProps.innerHTML = emptyMsg;
      if (arPropsType) arPropsType.textContent = 'Board Info';
      if (arProps) arProps.innerHTML = emptyMsg;
      schFooter.innerHTML = '';
      pcbFooter.innerHTML = '';
      if (schPageLbl) schPageLbl.textContent = 'Page —';
      if (layerSwatch) layerSwatch.style.background = 'transparent';
      if (activeLayerLbl) {
        activeLayerLbl.textContent = '—';
        activeLayerLbl.title = '';
        activeLayerLbl.classList.remove('cp-layer-sm');
      }
      updateSchPageNavButtons();
      updatePcbLayerNavButtons();
      refreshViewportsDropdown();
      pcbHint.hidden = true;
      pcbHint.innerHTML = '';
      renderAll();
    },
    syncDynamicShortcutTitles: () => {
      try { update3dModeButtons(); } catch (_) {}
      try { arUpdateToolbarVisuals(); } catch (_) {}
    },
  };

  if (location.hash === '#original-schematic' && typeof activateTab === 'function') {
    activateTab('cross-probe');
  }
  if (location.hash === '#cross-probe' || panel.classList.contains('active')) {
    setTimeout(syncTabState, 20);
  }
})();
"""

STANDALONE_VIEWER_TEMPLATE = r"""<!DOCTYPE html>
__HTML_HEADER_COMMENT__<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="referrer" content="no-referrer" />
  <title>__TITLE__</title>
__PWA_HEAD_TAGS__
  <style>
    @font-face {
      font-family: 'Roboto';
      font-style: normal;
      font-weight: 400;
      font-display: swap;
      src: url('./fonts/roboto-400.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Roboto';
      font-style: normal;
      font-weight: 600;
      font-display: swap;
      src: url('./fonts/roboto-600.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Roboto Mono';
      font-style: normal;
      font-weight: 400;
      font-display: swap;
      src: url('./fonts/roboto-mono-400.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Roboto Mono';
      font-style: normal;
      font-weight: 600;
      font-display: swap;
      src: url('./fonts/roboto-mono-600.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Roboto Mono';
      font-style: normal;
      font-weight: 700;
      font-display: swap;
      src: url('./fonts/roboto-mono-700.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Space Grotesk';
      font-style: normal;
      font-weight: 500;
      font-display: swap;
      src: url('./fonts/space-grotesk-500.woff2') format('woff2');
    }
    @font-face {
      font-family: 'Space Grotesk';
      font-style: normal;
      font-weight: 700;
      font-display: swap;
      src: url('./fonts/space-grotesk-700.woff2') format('woff2');
    }

    :root,
    :root[data-theme="dark"] {
      --xp-c1: #38bdf8;
      --xp-c2: #c084fc;
      --xp-c3: #fb923c;
      --xp-tick: #525660;

      --gem-bg: #131314;
      --gem-sidebar: #1E1F20;
      --gem-surface: #282A2C;
      --gem-hover: #333537;
      --gem-border: #444746;
      --gem-ink: #E3E3E3;
      --gem-muted: #C4C7C5;
      --gem-ring: #A8C7FA;
      --focus-ring: var(--gem-ring);
      --gem-tooltip-bg: #E3E3E3;
      --gem-tooltip-ink: #1F1F1F;

      --ground: #131314;
      --surface: #1E1F20;
      --surface-variant: #282A2C;
      --surface-elevated: #333537;
      --ink: #E3E3E3;
      --ink-muted: #C4C7C5;
      --line: #3C4043;
      --line-strong: #5F6368;
      --primary: #A8C7FA;
      --primary-ink: #062E6F;
      --radius-button: 8px;
      /* HARD UI RULES (now and future):
         1. All buttons in GUI panels and windows MUST have height = --ui-btn-height (36px, matching Clear Local Data in Settings).
         2. All buttons in SCH/PCB/3D/AR horizontal toolbar panels MUST remain compact with uniform height = --ui-toolbar-btn-height (24px).
         3. All button groups in GUI MUST repeat the Settings "Appearance Theme" (.gem-seg) style. */
      --ui-btn-height: 36px;
      --ui-toolbar-btn-height: 24px;
      --font-sans: "Roboto", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --font-label: "Roboto Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --font-mono: var(--font-label);
      --cp-masthead-h: 0px;
    }
    :root[data-theme="light"] {
      --xp-c1: #0284c7;
      --xp-c2: #9333ea;
      --xp-c3: #ea580c;
      --xp-tick: #94a3b8;

      --gem-bg: #FFFFFF;
      --gem-sidebar: #F0F4F9;
      --gem-surface: #FFFFFF;
      --gem-hover: #E1E7F0;
      --gem-border: #DADCE0;
      --gem-ink: #1F1F1F;
      --gem-muted: #444746;
      --gem-ring: #0B57D0;
      --focus-ring: var(--gem-ring);
      --gem-tooltip-bg: #1F1F1F;
      --gem-tooltip-ink: #FFFFFF;

      --ground: #FFFFFF;
      --surface: #FFFFFF;
      --surface-variant: #F0F4F9;
      --surface-elevated: #E9EEF6;
      --ink: #1F1F1F;
      --ink-muted: #444746;
      --line: #DADCE0;
      --line-strong: #C4C7C5;
      --primary: #0B57D0;
      --primary-ink: #FFFFFF;
    }
    :root[data-theme="papal"] {
      --xp-c1: #0284c7;
      --xp-c2: #9333ea;
      --xp-c3: #ea580c;
      --xp-tick: #a16207;

      --gem-bg: #FFF8D6;
      --gem-sidebar: #FDE68A;
      --gem-surface: #FFFDF5;
      --gem-hover: #FCD34D;
      --gem-border: #EAB308;
      --gem-ink: #2B1D00;
      --gem-muted: #714E00;
      --gem-ring: #B45309;
      --focus-ring: var(--gem-ring);
      --gem-tooltip-bg: #3B2600;
      --gem-tooltip-ink: #FFFDF5;

      --ground: #FFF8D6;
      --surface: #FFFDF5;
      --surface-variant: #FDE68A;
      --surface-elevated: #FCD34D;
      --ink: #2B1D00;
      --ink-muted: #714E00;
      --line: #EAB308;
      --line-strong: #CA8A04;
      --primary: #FFD100;
      --primary-ink: #2B1D00;
    }

    html, body {
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: var(--gem-bg);
      color: var(--gem-ink);
      font-family: var(--font-sans);
    }
    button, input, select, textarea {
      font-family: inherit;
    }
    button:focus-visible,
    a:focus-visible,
    input:focus-visible,
    select:focus-visible,
    textarea:focus-visible,
    [tabindex]:focus-visible,
    [role="button"]:focus-visible {
      outline: 2px solid var(--focus-ring);
      outline-offset: 2px;
    }
    .gem-search-modal :is(button, a, input, select, textarea, [tabindex], [role="button"]):focus-visible,
    .gem-sidebar :is(button, a, input, select, textarea, [tabindex], [role="button"]):focus-visible,
    .gem-topbar :is(button, a, input, select, textarea, [tabindex], [role="button"]):focus-visible {
      outline-offset: -2px;
    }

    .gem-shell {
      display: flex;
      width: 100%;
      height: 100vh;
      height: 100dvh;
      overflow: hidden;
      background: var(--gem-bg);
    }

    /* ── GEMINI-STYLE COLLAPSIBLE SIDEBAR ─────────────────────────────── */
    .gem-sidebar {
      box-sizing: border-box;
      width: 60px;
      flex: 0 0 60px;
      height: 100%;
      display: flex;
      flex-direction: column;
      background: var(--gem-sidebar);
      border-right: 1px solid var(--gem-border);
      padding: 12px 10px;
      gap: 10px;
      overflow: visible;
      transition: width 0.28s cubic-bezier(0.2, 0, 0, 1), flex-basis 0.28s cubic-bezier(0.2, 0, 0, 1);
      z-index: 30;
      user-select: none;
    }
    .gem-sidebar.expanded {
      width: 256px;
      flex-basis: 256px;
      padding: 12px 10px;
    }
    .gem-sidebar * {
      box-sizing: border-box;
    }

    .gem-top {
      display: flex;
      align-items: center;
      justify-content: flex-start;
      gap: 0;
      min-height: 40px;
      width: 100%;
      position: relative;
    }

    .gem-brand-link {
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: flex-start;
      height: 40px;
      min-width: 40px;
      max-width: 40px;
      border-radius: 999px;
      text-decoration: none;
      color: var(--gem-ink);
      cursor: pointer;
      padding: 0;
      flex: 0 0 auto;
      transition: max-width 0.28s cubic-bezier(0.2, 0, 0, 1), background 0.16s ease;
    }
    .gem-sidebar.expanded .gem-brand-link {
      max-width: 184px;
      flex: 1 1 auto;
      min-width: 0;
      border-radius: 10px;
      cursor: default;
    }
    .gem-logo-box {
      width: 40px;
      height: 40px;
      flex: 0 0 40px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition: background 0.16s ease;
    }
    .gem-sidebar:not(.expanded) .gem-brand-link:hover .gem-logo-box,
    .gem-sidebar:not(.expanded) .gem-brand-link:focus-visible .gem-logo-box {
      background: var(--gem-hover);
    }
    .gem-logo-svg {
      width: 26px;
      height: 26px;
      display: block;
    }

    .gem-brand-title {
      display: inline-block;
      min-width: 0;
      max-width: 0;
      opacity: 0;
      margin-left: 0;
      font-family: 'Space Grotesk', var(--font-sans);
      font-size: 20px;
      line-height: 1;
      letter-spacing: -0.03em;
      color: var(--gem-ink);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      padding: 2px 0;
      transform: translateY(-1px);
      pointer-events: none;
      transition: opacity 0.18s ease, max-width 0.28s cubic-bezier(0.2, 0, 0, 1), margin-left 0.28s cubic-bezier(0.2, 0, 0, 1);
    }
    .xprobe-wordmark {
      display: inline;
      font-family: 'Space Grotesk', var(--font-sans);
      letter-spacing: -0.03em;
      white-space: nowrap;
    }
    .gem-brand-title .xprobe-x,
    .xprobe-wordmark .xprobe-x {
      font-weight: 700;
      background: linear-gradient(135deg, var(--xp-c1) 0%, var(--xp-c2) 50%, var(--xp-c3) 100%);
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
      -webkit-text-fill-color: transparent;
    }
    .gem-brand-title .xprobe-probe,
    .xprobe-wordmark .xprobe-probe {
      font-weight: 500;
      color: var(--gem-ink);
    }
    .gem-sidebar.expanded .gem-brand-title {
      max-width: 140px;
      opacity: 1;
      margin-left: 4px;
      pointer-events: auto;
    }

    .gem-top-actions {
      display: flex;
      align-items: center;
      gap: 2px;
      margin-left: auto;
      min-width: 0;
      max-width: 0;
      opacity: 0;
      overflow: visible;
      pointer-events: none;
      transition: opacity 0.16s ease, max-width 0.28s cubic-bezier(0.2, 0, 0, 1);
    }
    .gem-sidebar.expanded .gem-top-actions {
      max-width: 86px;
      opacity: 1;
      pointer-events: auto;
    }
    .gem-sidebar:not(.expanded) .gem-top-actions {
      overflow: hidden;
      visibility: hidden;
    }

    .gem-top-btn {
      position: relative;
      width: 40px;
      height: 40px;
      flex: 0 0 40px;
      border-radius: 50%;
      border: none;
      background: transparent;
      color: var(--gem-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: background 0.15s ease, color 0.15s ease;
    }
    .gem-top-btn:hover,
    .gem-top-btn:focus-visible {
      background: var(--gem-hover);
      color: var(--gem-ink);
    }
    .gem-top-btn svg {
      width: 20px;
      height: 20px;
      flex-shrink: 0;
    }

    .gem-collapse-btn .gem-collapse-ico-hover {
      display: none;
    }
    .gem-collapse-btn:hover .gem-collapse-ico-default,
    .gem-collapse-btn:focus-visible .gem-collapse-ico-default {
      display: none;
    }
    .gem-collapse-btn:hover .gem-collapse-ico-hover,
    .gem-collapse-btn:focus-visible .gem-collapse-ico-hover {
      display: block;
    }

    /* ── GEMINI-STYLE PILL TOOLTIPS ───────────────────────────────────── */
    .gem-logo-tooltip,
    .gem-tip {
      position: absolute;
      left: 50px;
      top: 50%;
      transform: translateY(-50%);
      padding: 6px 12px;
      border-radius: 999px;
      background: var(--gem-tooltip-bg);
      color: var(--gem-tooltip-ink);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 400;
      line-height: 1.2;
      white-space: nowrap;
      pointer-events: none;
      opacity: 0;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
      transition: opacity 0.14s ease;
      z-index: 80;
    }
    /* Collapsed logo tooltip ("Open sidebar") -> right of logo; hidden in expanded state */
    .gem-sidebar:not(.expanded) .gem-brand-link:hover .gem-logo-tooltip,
    .gem-sidebar:not(.expanded) .gem-brand-link:focus-visible .gem-logo-tooltip {
      opacity: 1;
    }
    .gem-sidebar.expanded .gem-brand-link .gem-logo-tooltip {
      display: none !important;
      opacity: 0 !important;
    }
    /* Collapse button tooltip ("Close sidebar") -> to the left of the collapse icon */
    .gem-collapse-btn .gem-tip {
      left: auto;
      right: calc(100% + 10px);
      top: 50%;
      transform: translateY(-50%);
    }
    .gem-sidebar.expanded .gem-collapse-btn:hover .gem-tip,
    .gem-sidebar.expanded .gem-collapse-btn:focus-visible .gem-tip {
      opacity: 1;
    }
    /* Search button tooltip ("Search items ...") -> beneath the search icon in both states */
    .gem-search-top-btn .gem-tip {
      left: 50%;
      top: calc(100% + 8px);
      transform: translateX(-50%);
    }
    .gem-sidebar.expanded .gem-search-top-btn:hover .gem-tip,
    .gem-sidebar.expanded .gem-search-top-btn:focus-visible .gem-tip {
      opacity: 1;
    }
    .gem-search-collapsed-btn .gem-tip {
      left: 0;
      top: calc(100% + 8px);
      transform: none;
    }
    .gem-sidebar:not(.expanded) .gem-search-collapsed-btn:hover .gem-tip,
    .gem-sidebar:not(.expanded) .gem-search-collapsed-btn:focus-visible:not([data-tip-suppressed]) .gem-tip,
    .gem-sidebar:not(.expanded) .gem-nav-row:hover .gem-tip,
    .gem-sidebar:not(.expanded) .gem-nav-row:focus-visible:not([data-tip-suppressed]) .gem-tip {
      opacity: 1;
    }
    .gem-sidebar.expanded .gem-nav-row .gem-tip,
    .gem-sidebar.expanded .gem-search-collapsed-btn .gem-tip {
      display: none;
    }

    /* ── SIDEBAR NAVIGATION LIST (NO HORIZONTAL SEPARATORS) ───────────── */
    .gem-view-nav {
      display: flex;
      flex-direction: column;
      gap: 4px;
      padding: 0;
    }
    .gem-nav-row {
      position: relative;
      display: flex;
      align-items: center;
      justify-content: flex-start;
      gap: 0;
      width: 100%;
      height: 40px;
      flex-shrink: 0;
      margin: 0;
      padding: 0 10px;
      border-radius: 999px;
      border: none;
      background: transparent;
      color: var(--gem-muted);
      font-family: var(--font-sans);
      font-size: 13.5px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s ease, color 0.15s ease;
    }
    .gem-nav-row svg {
      width: 20px;
      height: 20px;
      flex-shrink: 0;
    }
    .gem-nav-row:hover,
    .gem-nav-row:focus-visible {
      background: var(--gem-hover);
      color: var(--gem-ink);
    }
    .gem-nav-row.active {
      background: var(--gem-hover);
      color: var(--gem-ring);
    }
    .gem-nav-row:disabled {
      opacity: 0.35;
      cursor: not-allowed;
    }
    .gem-nav-row:disabled:hover {
      background: transparent;
      color: var(--gem-muted);
    }
    .gem-nav-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      max-width: 0;
      opacity: 0;
      margin-left: 0;
      overflow: hidden;
      white-space: nowrap;
      transition: opacity 0.16s ease, max-width 0.28s cubic-bezier(0.2, 0, 0, 1), margin-left 0.28s cubic-bezier(0.2, 0, 0, 1);
    }
    .gem-sidebar.expanded .gem-nav-label {
      flex: 1 1 auto;
      justify-content: space-between;
      max-width: 210px;
      opacity: 1;
      margin-left: 12px;
    }
    .gem-nav-divider {
      height: 1px;
      background: var(--gem-border);
      margin: 4px 8px;
      flex-shrink: 0;
    }
    .gem-split-badge {
      flex-shrink: 0;
      white-space: nowrap;
    }

    /* Collapsed-only Search row right below PCB Layout */
    .gem-search-collapsed-btn {
      position: relative;
      width: 40px;
      height: 40px;
      border-radius: 50%;
      border: none;
      background: transparent;
      color: var(--gem-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      margin: 0;
      transition: background 0.15s ease, color 0.15s ease, height 0.22s cubic-bezier(0.2, 0, 0, 1), opacity 0.16s ease;
    }
    .gem-search-collapsed-btn:hover,
    .gem-search-collapsed-btn:focus-visible {
      background: var(--gem-hover);
      color: var(--gem-ink);
    }
    .gem-search-collapsed-btn svg {
      width: 20px;
      height: 20px;
      flex-shrink: 0;
    }
    .gem-sidebar.expanded .gem-search-collapsed-btn {
      height: 0;
      opacity: 0;
      margin-top: -4px;
      pointer-events: none;
      overflow: hidden;
    }

    .gem-spacer {
      flex: 1 1 auto;
    }

    .gem-bottom {
      display: flex;
      flex-direction: column;
      gap: 4px;
      flex-shrink: 0;
      padding-top: 0;
    }
    .gem-credits {
      margin-top: 2px;
      padding-top: 10px;
      border-top: 1px solid var(--gem-border);
      display: flex;
      flex-direction: row;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 6px 8px;
      font-family: var(--font-sans);
      color: var(--gem-muted);
      text-align: left;
    }
    .gem-credits-block {
      display: inline-flex;
      align-items: center;
      height: 22px;
      font-size: 11px;
      line-height: 1;
      white-space: nowrap;
      box-sizing: border-box;
    }
    .gem-credits-link {
      background: none;
      border: none;
      padding: 0;
      font-family: inherit;
      font-size: 11px;
      color: var(--gem-muted);
      opacity: 0.85;
      cursor: pointer;
      border-bottom: 1px dotted var(--gem-muted);
      transition: color 0.14s, opacity 0.14s, border-color 0.14s;
    }
    .gem-credits-link:hover {
      color: var(--gem-ink);
      opacity: 1;
      border-bottom-color: var(--gem-ink);
    }
    .gem-credits-owner {
      color: var(--gem-muted);
      opacity: 0.82;
    }
    .gem-credits-mail {
      color: inherit;
      text-decoration: none;
      border-bottom: 1px dotted var(--gem-muted);
      transition: color 0.14s, border-color 0.14s;
    }
    .gem-credits-mail:hover {
      color: var(--gem-ink);
      border-bottom-color: var(--gem-ink);
    }
    .gem-ver-badge {
      display: inline-flex;
      align-items: center;
      padding: 2px 7px;
      border-radius: 4px;
      border: 1px solid rgba(52, 211, 153, 0.5);
      background: rgba(52, 211, 153, 0.08);
      color: #34D399;
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.02em;
      line-height: 1.2;
    }
    :root[data-theme="light"] .gem-ver-badge {
      border-color: rgba(4, 108, 78, 0.45);
      background: rgba(5, 150, 105, 0.08);
      color: #046C4E;
    }
    :root[data-theme="papal"] .gem-ver-badge {
      border-color: rgba(180, 83, 9, 0.45);
      background: rgba(245, 158, 11, 0.16);
      color: #92400E;
    }
    .gem-buycoffee-link {
      display: inline-flex;
      align-items: center;
      height: 100%;
      line-height: 0;
      border-radius: 5px;
      transition: opacity 0.14s;
    }
    .gem-buycoffee-link:hover {
      opacity: 0.9;
    }
    .gem-buycoffee-img {
      height: 22px;
      width: auto;
      aspect-ratio: 112 / 25;
      display: block;
    }
    .gem-buycoffee-light {
      display: none;
    }
    .gem-buycoffee-dark {
      display: block;
    }
    :root[data-theme="light"] .gem-buycoffee-light,
    :root[data-theme="papal"] .gem-buycoffee-light {
      display: block;
    }
    :root[data-theme="light"] .gem-buycoffee-dark,
    :root[data-theme="papal"] .gem-buycoffee-dark {
      display: none;
    }
    .gem-terms-body {
      padding: 14px 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      font-size: 12.5px;
      line-height: 1.5;
      color: var(--gem-muted);
      max-height: min(76vh, 600px);
      max-height: min(76dvh, 600px);
      overflow-y: auto;
    }
    .gem-terms-body h3 {
      margin: 4px 0 0;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--gem-ink);
    }
    .gem-terms-body p {
      margin: 0;
    }
    .gem-terms-body a {
      color: var(--gem-ring);
      text-decoration: none;
    }
    .gem-terms-body a:hover {
      text-decoration: underline;
    }
    .gem-license-viewer {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin: 4px 0 2px;
    }
    .gem-license-details {
      border: 1px solid var(--gem-border, rgba(128, 128, 128, 0.28));
      border-radius: 8px;
      background: var(--gem-surface, rgba(128, 128, 128, 0.06));
      overflow: hidden;
    }
    .gem-license-details > summary {
      cursor: pointer;
      padding: 8px 11px;
      font-size: 12px;
      font-weight: 600;
      color: var(--gem-ink);
      user-select: none;
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .gem-license-details > summary::-webkit-details-marker {
      display: none;
    }
    .gem-license-details > summary::after {
      content: "Show";
      font-size: 11px;
      font-weight: 500;
      color: var(--gem-ring);
      flex-shrink: 0;
    }
    .gem-license-details[open] > summary {
      border-bottom: 1px solid var(--gem-border, rgba(128, 128, 128, 0.22));
    }
    .gem-license-details[open] > summary::after {
      content: "Hide";
    }
    .gem-license-details:not([open]) > .gem-license-pre {
      display: none;
    }
    .gem-license-pre {
      margin: 0;
      padding: 10px 12px;
      max-height: 240px;
      overflow: auto;
      font-family: var(--font-mono);
      font-size: 11px;
      line-height: 1.45;
      color: var(--gem-ink);
      background: var(--gem-bg, rgba(0, 0, 0, 0.14));
      white-space: pre-wrap;
      word-break: break-word;
      user-select: text;
    }

    /* ── HOW-TO-USE MODAL ─────────────────────────────────────────────── */
    .gem-modal.gem-howto-modal {
      max-width: 780px;
    }
    .howto-body {
      padding: 14px 18px 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-height: min(82vh, 720px);
      max-height: min(82dvh, 720px);
      overflow-y: auto;
      overflow-x: hidden;
    }
    .howto-tabs.gem-seg {
      width: 100%;
      flex-shrink: 0;
    }
    .howto-tabs.gem-seg .gem-seg-btn {
      flex: 1 1 0;
      min-width: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .howto-panels {
      display: flex;
      flex-direction: column;
      min-width: 0;
      overflow-x: hidden;
    }
    .howto-panel {
      display: none;
      flex-direction: column;
      gap: 10px;
      min-width: 0;
    }
    .howto-panel.active {
      display: flex;
    }
    .howto-intro {
      margin: 0;
      font-size: 12.5px;
      line-height: 1.5;
      color: var(--gem-muted);
    }
    .howto-mode-list {
      display: flex;
      flex-direction: row;
      align-items: stretch;
      gap: 12px;
      min-width: 0;
      overflow-x: auto;
      overflow-y: hidden;
      scroll-snap-type: x mandatory;
      scroll-behavior: smooth;
      -webkit-overflow-scrolling: touch;
      overscroll-behavior-x: contain;
      padding: 2px 2px 8px;
      scrollbar-width: thin;
      scrollbar-color: var(--gem-border) transparent;
    }
    .howto-mode-list::-webkit-scrollbar {
      height: 6px;
    }
    .howto-mode-list::-webkit-scrollbar-track {
      background: transparent;
    }
    .howto-mode-list::-webkit-scrollbar-thumb {
      background: var(--gem-border);
      border-radius: 999px;
    }
    .howto-mode-list::-webkit-scrollbar-thumb:hover {
      background: var(--line-strong);
    }
    .howto-mode-card {
      flex: 0 0 clamp(256px, 52%, 376px);
      scroll-snap-align: start;
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 12px;
      border-radius: 14px;
      background: var(--gem-surface);
      border: 1px solid var(--gem-border);
      box-sizing: border-box;
      min-width: 0;
      transition: border-color 0.16s;
    }
    .howto-mode-card:hover {
      border-color: var(--line-strong);
    }
    .howto-mode-media {
      position: relative;
      width: 100%;
      aspect-ratio: 4 / 3;
      border-radius: 10px;
      background: var(--gem-sidebar);
      border: 1px solid var(--gem-border);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      flex-shrink: 0;
      color: var(--gem-muted);
    }
    .howto-mode-media img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }
    .howto-mode-copy {
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }
    .howto-mode-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }
    .howto-mode-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--gem-ink);
    }
    .howto-mode-tag {
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 600;
      padding: 1px 6px;
      border-radius: 999px;
      background: var(--gem-bg);
      border: 1px solid var(--gem-border);
      color: var(--gem-muted);
    }
    .howto-mode-card p {
      margin: 0;
      font-size: 12px;
      line-height: 1.5;
      color: var(--gem-muted);
      overflow-wrap: anywhere;
    }
    .howto-table {
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
      font-size: 12px;
      line-height: 1.45;
      background: var(--gem-surface);
      border: 1px solid var(--gem-border);
      border-radius: 10px;
      overflow: hidden;
    }
    .howto-table th,
    .howto-table td {
      padding: 7px 9px;
      text-align: left;
      vertical-align: top;
      border-bottom: 1px solid var(--gem-border);
      overflow-wrap: anywhere;
      word-break: break-word;
    }
    .howto-table tr:last-child td {
      border-bottom: none;
    }
    .howto-table th {
      font-size: 11px;
      font-weight: 600;
      color: var(--gem-ink);
      background: var(--gem-bg);
    }
    .howto-table td {
      color: var(--gem-muted);
    }
    .howto-table td strong {
      color: var(--gem-ink);
      font-weight: 600;
    }
    .howto-table code,
    .howto-mode-card code {
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 1px 4px;
      border-radius: 4px;
      background: var(--gem-bg);
      color: var(--gem-ink);
    }
    .howto-kbd {
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      padding: 1px 6px;
      border-radius: 5px;
      background: var(--gem-bg);
      border: 1px solid var(--gem-border);
      color: var(--gem-ink);
      white-space: nowrap;
    }
    .howto-kbd.is-disabled {
      opacity: 0.45;
      text-decoration: line-through;
    }
    .howto-col-comb { width: 24%; }
    .howto-col-modes { width: 18%; }
    .howto-col-pros { width: 29%; }
    .howto-col-cons { width: 29%; }
    .howto-col-key { width: 24%; }
    .howto-col-scope { width: 22%; }
    .howto-col-act { width: 54%; }
    @media (max-width: 640px) {
      .howto-body {
        padding: 12px 12px 14px;
      }
      .howto-mode-card {
        flex: 0 0 88%;
      }
      .howto-table {
        font-size: 11px;
      }
      .howto-table th,
      .howto-table td {
        padding: 6px 6px;
      }
    }
    @media (orientation: landscape) and (max-height: 540px) {
      .gem-modal.gem-howto-modal .gem-modal-head {
        padding: 10px 16px;
      }
      .howto-body {
        padding: 10px 14px;
        gap: 8px;
        max-height: calc(100vh - 64px);
        max-height: calc(100dvh - 64px);
      }
      .howto-panel {
        gap: 8px;
      }
      .howto-intro {
        font-size: 11.5px;
        line-height: 1.35;
      }
      .howto-mode-list {
        padding: 2px 2px 6px;
      }
      .howto-mode-card {
        flex: 0 0 min(88%, calc(clamp(120px, calc(100vh - 212px), 240px) * 28 / 9 + 34px));
        flex: 0 0 min(88%, calc(clamp(120px, calc(100dvh - 212px), 240px) * 28 / 9 + 34px));
        display: grid;
        grid-template-columns: minmax(0, 3fr) minmax(0, 4fr);
        align-items: start;
        gap: 12px;
        padding: 10px;
      }
      .howto-mode-media {
        width: 100%;
        height: auto;
        aspect-ratio: 4 / 3;
      }
      .howto-mode-copy {
        min-width: 0;
        gap: 3px;
      }
      .howto-mode-card p {
        font-size: 11.5px;
        line-height: 1.36;
      }
    }
    @media (max-width: 440px) {
      .gem-credits {
        gap: 4px;
      }
      .gem-credits-block {
        height: 18px;
      }
      .gem-credits-block,
      .gem-credits-link {
        font-size: 9.5px;
      }
      .gem-ver-badge {
        font-size: 9.5px;
        padding: 1px 4px;
      }
      .gem-buycoffee-img {
        height: 18px;
      }
    }

    /* ── CENTERED SEARCH OVERLAY MODAL (GEMINI STYLE) ─────────────────── */
    .gem-search-backdrop {
      position: fixed;
      inset: 0;
      z-index: 105;
      display: none;
      align-items: center;
      justify-content: center;
      padding: clamp(24px, 6vh, 56px) 16px;
      background: rgba(0, 0, 0, 0.56);
      backdrop-filter: blur(2px);
    }
    .gem-search-backdrop.open {
      display: flex;
      animation: gemBackdropIn 0.18s cubic-bezier(0.2, 0, 0, 1) both;
    }
    .gem-search-backdrop.open .gem-search-modal {
      animation: gemModalIn 0.22s cubic-bezier(0.2, 0, 0, 1) both;
    }
    .gem-search-modal {
      width: min(640px, 100%);
      height: 100%;
      display: flex;
      flex-direction: column;
      border-radius: 24px;
      background: var(--gem-sidebar);
      color: var(--gem-ink);
      border: 1px solid var(--gem-border);
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55);
      overflow: hidden;
      font-family: var(--font-sans);
    }
    .gem-search-modal-head {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px 14px 12px 20px;
      flex-shrink: 0;
    }
    .gem-search-modal-head > svg {
      width: 20px;
      height: 20px;
      color: var(--gem-muted);
      flex-shrink: 0;
    }
    .gem-search-modal-head input {
      flex: 1;
      min-width: 0;
      border: none;
      border-radius: 10px;
      background: transparent;
      color: var(--gem-ink);
      font-family: var(--font-sans);
      font-size: 16px;
      line-height: 1.4;
      padding: 6px 10px;
    }
    .gem-search-modal-head input::placeholder {
      color: var(--gem-muted);
    }
    .gem-search-clear-btn {
      display: none;
      height: 34px;
      padding: 0 14px;
      border-radius: 10px;
      border: none;
      background: transparent;
      color: var(--gem-ink);
      font-family: var(--font-sans);
      font-size: 13.5px;
      font-weight: 500;
      cursor: pointer;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition: background 0.14s ease;
    }
    .gem-search-clear-btn.visible {
      display: inline-flex;
    }
    .gem-search-clear-btn:hover,
    .gem-search-clear-btn:focus-visible {
      background: var(--gem-hover);
    }
    .gem-search-close-btn {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      border: none;
      background: transparent;
      color: var(--gem-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      flex-shrink: 0;
      transition: background 0.14s ease, color 0.14s ease;
    }
    .gem-search-close-btn:hover,
    .gem-search-close-btn:focus-visible {
      background: var(--gem-hover);
      color: var(--gem-ink);
    }
    .gem-search-close-btn svg {
      width: 20px;
      height: 20px;
    }

    .gem-search-results {
      flex: 1 1 auto;
      min-height: 0;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 4px 14px 16px;
      scrollbar-width: thin;
      scrollbar-color: var(--gem-hover) transparent;
    }
    .gem-search-results[hidden] {
      display: none;
    }
    .gem-search-section-lbl {
      padding: 12px 26px 6px;
      font-size: 12.5px;
      font-weight: 500;
      color: var(--gem-muted);
      flex-shrink: 0;
    }
    .gem-search-section-lbl[hidden] {
      display: none;
    }
    .gem-search-no-results {
      padding: 32px 30px;
      text-align: center;
      font-size: 14px;
      line-height: 1.5;
      color: var(--gem-muted);
    }
    .gem-search-no-results:empty {
      padding: 0;
    }
    .gem-search-item {
      display: flex;
      flex-direction: column;
      gap: 2px;
      width: 100%;
      padding: 9px 12px;
      border: 1px solid transparent;
      border-radius: 12px;
      background: transparent;
      color: var(--gem-ink);
      text-align: left;
      cursor: pointer;
      transition: background 0.12s, border-color 0.12s;
    }
    .gem-search-item:hover,
    .gem-search-item.active {
      background: var(--gem-hover);
      border-color: var(--gem-border);
    }
    .gem-search-item-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .gem-search-id {
      font-family: var(--font-mono);
      font-size: 13px;
      font-weight: 600;
      color: var(--gem-ink);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .gem-search-pills {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      flex-shrink: 0;
    }
    .gem-badge {
      padding: 1px 6px;
      border-radius: 999px;
      font-family: var(--font-mono);
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.03em;
    }
    .gem-badge-comp {
      background: rgba(250, 204, 21, 0.16);
      color: #FACC15;
    }
    :root[data-theme="light"] .gem-badge-comp {
      background: rgba(217, 119, 6, 0.14);
      color: #B45309;
    }
    :root[data-theme="papal"] .gem-badge-comp {
      background: rgba(217, 119, 6, 0.18);
      color: #92400E;
    }
    .gem-badge-net {
      background: rgba(56, 189, 248, 0.16);
      color: #38BDF8;
    }
    :root[data-theme="light"] .gem-badge-net {
      background: rgba(2, 132, 199, 0.14);
      color: #0369A1;
    }
    :root[data-theme="papal"] .gem-badge-net {
      background: rgba(180, 83, 9, 0.12);
      color: #78350F;
    }
    .gem-badge-field {
      background: var(--gem-surface);
      color: var(--gem-muted);
      border: 1px solid var(--gem-border);
    }
    .gem-search-sub {
      font-size: 12px;
      color: var(--gem-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    /* ── MAIN VIEWER CONTAINER ────────────────────────────────────────── */
    main.wrap.gem-main {
      flex: 1 1 auto;
      min-width: 0;
      width: auto;
      height: 100%;
      max-width: none;
      margin: 0;
      padding: 0;
      overflow: hidden;
    }
    main.wrap.gem-main .cp-workspace {
      height: 100%;
    }

    /* ── MOBILE / SMALL-WINDOW TOP TOOLBAR & OVERLAY SIDEBAR ──────────── */
    .gem-topbar {
      display: none;
      position: relative;
      flex: 0 0 auto;
      align-items: center;
      gap: 4px;
      height: calc(48px + env(safe-area-inset-top, 0px));
      padding: env(safe-area-inset-top, 0px) max(8px, env(safe-area-inset-right, 0px)) 0 max(8px, env(safe-area-inset-left, 0px));
      background: var(--gem-sidebar);
      border-bottom: 1px solid var(--gem-border);
      z-index: 35;
      user-select: none;
      box-sizing: border-box;
    }
    .gem-topbar * {
      box-sizing: border-box;
    }
    .gem-topbar-menu-btn {
      width: 38px;
      height: 38px;
      flex: 0 0 38px;
      border-radius: 50%;
      border: 1px solid transparent;
      background: transparent;
      color: var(--gem-ink);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: background 0.15s ease, border-color 0.15s ease;
    }
    .gem-topbar-menu-btn:hover,
    .gem-topbar-menu-btn:focus-visible {
      background: var(--gem-hover);
      border-color: color-mix(in srgb, var(--gem-ring) 42%, transparent);
    }
    .gem-topbar-menu-btn .gem-logo-svg {
      width: 24px;
      height: 24px;
    }

    .gem-topbar-mode-wrap {
      position: relative;
      display: inline-flex;
      align-items: center;
      min-width: 0;
    }
    .gem-topbar-mode-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 38px;
      padding: 0 10px 0 12px;
      border-radius: 999px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--gem-ink);
      cursor: pointer;
      min-width: 0;
      max-width: calc(100vw - 152px);
      transition: background 0.15s ease, border-color 0.15s ease;
    }
    .gem-topbar-mode-btn:hover,
    .gem-topbar-mode-btn:focus-visible,
    .gem-topbar-mode-btn[aria-expanded="true"] {
      background: var(--gem-hover);
      border-color: color-mix(in srgb, var(--gem-ring) 42%, transparent);
    }
    .gem-topbar-title {
      font-family: 'Space Grotesk', var(--font-sans);
      font-size: 19px;
      line-height: 1;
      letter-spacing: -0.03em;
      transform: translateY(-0.5px);
      flex-shrink: 0;
    }
    .gem-topbar-mode-label {
      font-family: var(--font-sans);
      font-size: 16px;
      font-weight: 400;
      line-height: 1.1;
      color: var(--gem-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .gem-topbar-caret {
      width: 20px;
      height: 20px;
      flex-shrink: 0;
      color: var(--gem-muted);
      margin-left: -2px;
      transition: transform 0.18s ease, color 0.15s ease;
    }
    .gem-topbar-mode-btn:hover .gem-topbar-caret,
    .gem-topbar-mode-btn[aria-expanded="true"] .gem-topbar-caret {
      color: var(--gem-ink);
    }
    .gem-topbar-mode-btn[aria-expanded="true"] .gem-topbar-caret {
      transform: rotate(180deg);
    }

    .gem-topbar-actions {
      margin-left: auto;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      flex-shrink: 0;
    }
    .gem-topbar-more-wrap {
      position: relative;
      display: inline-flex;
      align-items: center;
      flex-shrink: 0;
    }
    .gem-topbar-add-btn,
    .gem-topbar-more-btn {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--gem-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }
    .gem-topbar-add-btn:hover,
    .gem-topbar-add-btn:focus-visible,
    .gem-topbar-more-btn:hover,
    .gem-topbar-more-btn:focus-visible,
    .gem-topbar-more-btn[aria-expanded="true"] {
      background: var(--gem-hover);
      color: var(--gem-ink);
      border-color: color-mix(in srgb, var(--gem-ring) 42%, transparent);
    }
    .gem-topbar-add-btn svg,
    .gem-topbar-more-btn svg {
      width: 22px;
      height: 22px;
    }

    .gem-topbar-popup {
      position: absolute;
      top: calc(100% + 6px);
      left: 0;
      min-width: 210px;
      padding: 6px;
      border-radius: 16px;
      background: var(--gem-surface);
      color: var(--gem-ink);
      border: 1px solid var(--gem-border);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
      display: flex;
      flex-direction: column;
      gap: 2px;
      z-index: 50;
      transform-origin: top left;
      opacity: 0;
      transform: translateY(-6px) scale(0.95);
      visibility: hidden;
      pointer-events: none;
      transition:
        opacity 0.16s cubic-bezier(0.2, 0, 0, 1),
        transform 0.2s cubic-bezier(0.2, 0, 0, 1),
        visibility 0s linear 0.2s;
    }
    .gem-topbar-popup.open {
      opacity: 1;
      transform: translateY(0) scale(1);
      visibility: visible;
      pointer-events: auto;
      transition:
        opacity 0.16s cubic-bezier(0.2, 0, 0, 1),
        transform 0.2s cubic-bezier(0.2, 0, 0, 1),
        visibility 0s linear 0s;
    }
    .gem-topbar-popup-right {
      left: auto;
      right: 0;
      min-width: 204px;
      transform-origin: top right;
    }
    .gem-topbar-popup-item {
      display: flex;
      align-items: center;
      gap: 12px;
      width: 100%;
      padding: 10px 12px;
      border: none;
      border-radius: 10px;
      background: transparent;
      color: var(--gem-ink);
      font-family: var(--font-sans);
      font-size: 14px;
      font-weight: 400;
      line-height: 1.25;
      text-align: left;
      cursor: pointer;
      transition: background 0.14s ease, color 0.14s ease;
    }
    .gem-topbar-popup-item:hover,
    .gem-topbar-popup-item:focus-visible {
      background: var(--gem-hover);
    }
    .gem-topbar-popup-item:disabled {
      opacity: 0.35;
      cursor: not-allowed;
    }
    .gem-topbar-popup-item:disabled:hover {
      background: transparent;
    }
    .gem-topbar-popup-ico {
      width: 20px;
      height: 20px;
      flex: 0 0 20px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--gem-muted);
    }
    .gem-topbar-popup-ico svg {
      width: 20px;
      height: 20px;
    }
    .gem-topbar-popup-item.selected {
      font-weight: 500;
    }
    .gem-topbar-popup-item.selected .gem-topbar-popup-ico {
      color: var(--gem-ring);
    }
    .gem-topbar-popup-check {
      opacity: 0;
      transition: opacity 0.12s ease;
    }
    .gem-topbar-popup-item.selected .gem-topbar-popup-check {
      opacity: 1;
    }
    .gem-topbar-popup-divider {
      height: 1px;
      background: var(--gem-border);
      margin: 4px 8px;
      flex-shrink: 0;
    }
    .gem-topbar-split-row {
      display: inline-flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex: 1 1 auto;
      min-width: 0;
    }

    .gem-sidebar-backdrop {
      position: fixed;
      inset: 0;
      z-index: 55;
      background: rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(1.5px);
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transition: opacity 0.24s cubic-bezier(0.2, 0, 0, 1), visibility 0s linear 0.24s;
    }

    @media (max-width: 960px), (max-height: 500px) {
      .gem-shell {
        flex-direction: column;
      }
      .gem-topbar {
        display: flex;
      }
      main.wrap.gem-main {
        flex: 1 1 auto;
        min-height: 0;
        width: 100%;
        height: auto;
      }
      .gem-sidebar-backdrop.open {
        opacity: 1;
        visibility: visible;
        pointer-events: auto;
        transition: opacity 0.24s cubic-bezier(0.2, 0, 0, 1), visibility 0s linear 0s;
      }
      .gem-sidebar {
        position: fixed;
        top: 0;
        left: 0;
        bottom: 0;
        width: min(264px, 84vw);
        flex: none;
        height: 100%;
        padding: max(12px, env(safe-area-inset-top, 0px)) 10px max(12px, env(safe-area-inset-bottom, 0px)) max(10px, env(safe-area-inset-left, 0px));
        gap: 10px;
        overflow: hidden;
        transform: translateX(-100%);
        pointer-events: none;
        visibility: hidden;
        z-index: 60;
        transition: transform 0.24s cubic-bezier(0.2, 0, 0, 1), visibility 0s linear 0.24s;
      }
      .gem-sidebar.expanded {
        width: min(264px, 84vw);
        flex-basis: auto;
        transform: translateX(0);
        pointer-events: auto;
        visibility: visible;
        box-shadow: 8px 0 32px rgba(0, 0, 0, 0.48);
        transition: transform 0.24s cubic-bezier(0.2, 0, 0, 1), visibility 0s linear 0s;
      }
      .gem-sidebar .gem-top {
        flex-shrink: 0;
      }
      .gem-sidebar .gem-brand-link {
        max-width: 184px;
        flex: 1 1 auto;
        min-width: 0;
        border-radius: 10px;
        cursor: default;
      }
      .gem-sidebar .gem-brand-title {
        max-width: 140px;
        opacity: 1;
        margin-left: 4px;
        pointer-events: auto;
      }
      .gem-sidebar .gem-top-actions {
        max-width: 86px;
        opacity: 1;
        pointer-events: auto;
        visibility: visible;
        overflow: visible;
      }
      .gem-sidebar .gem-view-nav {
        flex: 1 1 auto;
        min-height: 0;
        overflow-y: auto;
        overscroll-behavior: contain;
        scrollbar-width: thin;
        scrollbar-color: var(--gem-border) transparent;
      }
      .gem-sidebar .gem-nav-label {
        max-width: 210px;
        opacity: 1;
        margin-left: 12px;
      }
      .gem-sidebar .gem-search-collapsed-btn,
      .gem-sidebar .gem-spacer,
      .gem-sidebar .gem-logo-tooltip,
      .gem-sidebar .gem-tip {
        display: none !important;
      }
      .gem-sidebar .gem-bottom {
        flex-shrink: 0;
      }
    }
    .panel {
      display: none;
    }
    .panel.active {
      display: block;
      width: 100%;
      height: 100%;
    }

    /* ── SETTINGS MODAL ───────────────────────────────────────────────── */
    .gem-modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 100;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 12px;
      background: rgba(0, 0, 0, 0.58);
      backdrop-filter: blur(3px);
      overflow-y: auto;
    }
    @keyframes gemBackdropIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }
    @keyframes gemModalIn {
      from {
        opacity: 0;
        transform: translateY(8px) scale(0.96);
      }
      to {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }
    .gem-modal-backdrop.open {
      display: flex;
      animation: gemBackdropIn 0.18s cubic-bezier(0.2, 0, 0, 1) both;
    }
    .gem-modal-backdrop.open .gem-modal {
      animation: gemModalIn 0.22s cubic-bezier(0.2, 0, 0, 1) both;
    }
    .gem-modal {
      width: 100%;
      max-width: 496px;
      margin: auto;
      display: flex;
      flex-direction: column;
      border-radius: 16px;
      background: var(--gem-sidebar);
      color: var(--gem-ink);
      border: 1px solid var(--gem-border);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
      overflow: hidden;
      font-family: var(--font-sans);
    }
    .gem-modal-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 11px 16px;
      border-bottom: 1px solid var(--gem-border);
      flex-shrink: 0;
    }
    .gem-modal-title {
      font-size: 15px;
      font-weight: 600;
      margin: 0;
    }
    .gem-modal-x {
      width: 28px;
      height: 28px;
      border-radius: 50%;
      border: none;
      background: transparent;
      color: var(--gem-muted);
      font-size: 18px;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .gem-modal-x:hover {
      background: var(--gem-hover);
      color: var(--gem-ink);
    }
    .gem-modal-body {
      padding: 12px 16px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      min-height: 0;
    }
    .gem-add-files-section {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .gem-controls-row {
      display: flex;
      align-items: flex-end;
      gap: 12px;
      width: 100%;
    }
    .gem-theme-group {
      flex: 1.3;
      min-width: 0;
    }
    .gem-clear-group {
      flex: 0.85;
      min-width: 0;
    }
    .gem-clear-status {
      margin-top: 10px;
      font-size: 11.5px;
      line-height: 1.45;
      color: var(--gem-muted);
    }
    .gem-clear-status code {
      font-family: 'Roboto Mono', monospace;
      font-size: 11px;
      padding: 1px 4px;
      border-radius: 4px;
      background: var(--gem-surface-2, rgba(127, 127, 127, 0.12));
    }
    .gem-field-lbl {
      display: block;
      font-size: 12px;
      font-weight: 600;
      color: var(--gem-ink);
      margin-bottom: 5px;
    }
    .gem-seg {
      display: flex;
      width: 100%;
      height: var(--ui-btn-height, 36px);
      box-sizing: border-box;
      align-items: stretch;
      padding: 3px;
      border-radius: 10px;
      background: var(--gem-surface);
      border: 1px solid var(--gem-border);
      gap: 4px;
    }
    .gem-seg-btn {
      flex: 1;
      height: 100%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      padding: 0 10px;
      border: none;
      border-radius: 7px;
      background: transparent;
      color: var(--gem-muted);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.14s, color 0.14s;
    }
    .gem-seg-btn.active {
      background: var(--primary);
      color: var(--primary-ink);
    }
    .gem-seg-btn:focus-visible,
    .howto-tabs .gem-seg-btn:focus-visible {
      outline: 2px solid var(--gem-ring, var(--primary));
      outline-offset: 2px;
    }
    .gem-shortcuts-group {
      width: 100%;
      min-width: 0;
    }
    .gem-updates-group {
      width: 100%;
      min-width: 0;
    }
    .gem-updates-group[hidden] {
      display: none !important;
    }
    .gem-updates-row {
      display: flex;
      align-items: stretch;
      gap: 10px;
      width: 100%;
    }
    .gem-updates-row .gem-seg {
      flex: 1;
      min-width: 0;
    }
    .gem-btn.gem-update-check-btn {
      flex-shrink: 0;
      height: var(--ui-btn-height, 36px);
      padding: 0 14px;
      font-size: 12.5px;
      white-space: nowrap;
    }
    .gem-update-check-status {
      margin-top: 6px;
      font-size: 11.5px;
      line-height: 1.4;
      color: var(--gem-muted);
    }
    .gem-update-check-status:empty {
      display: none;
    }
    @media (max-width: 440px) {
      .gem-controls-row,
      .gem-updates-row {
        flex-direction: column;
        align-items: stretch;
      }
    }
    /* Below minimum screen height, modal scrolls cleanly from top on the backdrop. */
    @media (max-height: 430px) {
      .gem-modal-backdrop {
        align-items: flex-start;
      }
      .gem-modal {
        margin: 0 auto;
      }
    }
    .gem-dropzone {
      display: flex;
      flex-direction: row;
      align-items: center;
      justify-content: center;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1.5px dashed var(--gem-border);
      background: var(--gem-surface);
      color: var(--gem-ink);
      text-align: left;
      cursor: pointer;
      transition: border-color 0.16s, background 0.16s, box-shadow 0.16s;
      user-select: none;
    }
    .gem-dropzone:hover,
    .gem-dropzone:focus-visible {
      border-color: var(--gem-ring);
      background: var(--gem-hover);
      box-shadow: 0 0 0 2px rgba(138, 180, 248, 0.2);
    }
    .gem-dropzone.is-dragover {
      border-color: var(--primary);
      background: rgba(138, 180, 248, 0.12);
      box-shadow: 0 0 0 2px rgba(138, 180, 248, 0.28);
    }
    .gem-dropzone.is-disabled {
      opacity: 0.55;
      pointer-events: none;
      cursor: default;
    }
    .gem-dropzone-badge {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      background: rgba(59, 130, 246, 0.22);
      color: #BFDBFE;
      transition: background 0.18s, color 0.18s;
    }
    :root[data-theme="light"] .gem-dropzone-badge {
      background: rgba(11, 87, 208, 0.14);
      color: #0B57D0;
    }
    :root[data-theme="papal"] .gem-dropzone-badge {
      background: rgba(234, 179, 8, 0.24);
      color: #92400E;
    }
    .gem-dropzone.is-ready .gem-dropzone-badge {
      background: rgba(34, 197, 94, 0.22);
      color: #BBF7D0;
    }
    :root[data-theme="light"] .gem-dropzone.is-ready .gem-dropzone-badge,
    :root[data-theme="papal"] .gem-dropzone.is-ready .gem-dropzone-badge {
      background: rgba(5, 150, 105, 0.14);
      color: #059669;
    }
    .gem-dropzone-badge svg {
      width: 18px;
      height: 18px;
    }
    .gem-dropzone-badge svg[hidden] {
      display: none;
    }
    .gem-dropzone-copy {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .gem-dropzone-title {
      font-size: 12.5px;
      font-weight: 600;
      color: var(--gem-ink);
    }
    .gem-dropzone-sub {
      font-size: 11px;
      color: var(--gem-muted);
      line-height: 1.3;
    }
    .gem-btn {
      height: var(--ui-btn-height, 36px);
      box-sizing: border-box;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0 14px;
      border-radius: 8px;
      border: 1px solid var(--gem-border);
      background: var(--gem-surface);
      color: var(--gem-ink);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.14s, border-color 0.14s;
    }
    .gem-btn:hover {
      background: var(--gem-hover);
    }
    .gem-btn:focus-visible {
      outline: 2px solid var(--gem-ring, var(--primary));
      outline-offset: 2px;
    }
    .gem-btn:disabled {
      opacity: 0.42;
      cursor: not-allowed;
      pointer-events: none;
    }
    .gem-btn.gem-clear-btn {
      width: 100%;
      height: var(--ui-btn-height, 36px);
      box-sizing: border-box;
      padding: 0 12px;
      font-size: 12.5px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .gem-btn-primary {
      background: var(--primary);
      color: var(--primary-ink);
      border-color: var(--primary);
    }
    .gem-btn-primary:hover {
      opacity: 0.92;
    }
    .gem-btn-primary:disabled {
      opacity: 0.42;
      cursor: not-allowed;
      pointer-events: none;
    }
    .gem-single-actions {
      margin-top: 8px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }
    .gem-btn-sm {
      height: var(--ui-btn-height, 36px);
      box-sizing: border-box;
      padding: 0 12px;
      font-size: 12.5px;
      border-radius: 8px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .gem-folder-status {
      margin-top: 6px;
      padding: 8px 10px;
      border-radius: 8px;
      background: var(--gem-surface);
      border: 1px solid var(--gem-border);
      font-size: 11.5px;
      line-height: 1.38;
      color: var(--gem-muted);
      transition: border-color 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
    }
    .gem-folder-status.is-actionable {
      border-color: var(--gem-ring);
      background: color-mix(in srgb, var(--gem-ring) 8%, var(--gem-surface));
    }
    .gem-folder-status-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }
    .gem-folder-status-msg {
      flex: 1 1 200px;
      min-width: 0;
    }
    .gem-load-staged-btn {
      flex-shrink: 0;
    }
    .gem-folder-status code {
      font-family: var(--font-mono);
      color: var(--gem-ink);
      font-size: 11px;
    }
    .gem-chk-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 5px;
      margin-top: 6px;
    }
    .gem-chk-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 5px;
      padding: 4px 7px;
      border-radius: 6px;
      border: 1px solid var(--gem-border);
      background: var(--gem-bg);
      font-size: 11px;
      min-width: 0;
    }
    .gem-chk-item.ok {
      border-color: rgba(52, 211, 153, 0.45);
    }
    .gem-chk-item.missing {
      border-color: rgba(248, 113, 113, 0.65);
      background: rgba(248, 113, 113, 0.08);
    }
    .gem-chk-item.opt {
      border-style: dashed;
      border-color: var(--gem-border);
      opacity: 0.85;
    }
    .gem-chk-lbl {
      font-family: var(--font-mono);
      font-weight: 600;
      color: var(--gem-ink);
      white-space: nowrap;
    }
    .gem-chk-val {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--gem-muted);
    }
    .gem-chk-item.ok .gem-chk-val { color: #34D399; }
    .gem-chk-item.missing .gem-chk-val { color: #F87171; font-weight: 600; }
    .gem-chk-rm {
      flex-shrink: 0;
      width: 18px;
      height: 18px;
      border: 0;
      border-radius: 4px;
      background: transparent;
      color: var(--gem-muted);
      font-size: 13px;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0;
    }
    .gem-chk-rm:hover {
      background: rgba(248, 113, 113, 0.18);
      color: #F87171;
    }
    .gem-alert-info {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid rgba(138, 180, 248, 0.45);
      background: rgba(138, 180, 248, 0.10);
      color: var(--gem-ink);
      font-size: 12px;
      line-height: 1.45;
    }
    .gem-alert-err {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid rgba(248, 113, 113, 0.6);
      background: rgba(248, 113, 113, 0.12);
      color: #FCA5A5;
      font-size: 12px;
      line-height: 1.45;
    }
    .gem-alert-warn {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid rgba(251, 191, 36, 0.55);
      background: rgba(251, 191, 36, 0.11);
      color: #FDE68A;
      font-size: 12px;
      line-height: 1.48;
    }
    .gem-hint-modes {
      margin-top: 6px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12px;
      line-height: 1.45;
    }
    .gem-hint-rec {
      margin-top: 7px;
      padding: 7px 9px;
      border-radius: 7px;
      border: 1px solid rgba(138, 180, 248, 0.35);
      background: rgba(138, 180, 248, 0.08);
      font-size: 12px;
      line-height: 1.45;
    }
    :root[data-theme="light"] .gem-chk-item.ok .gem-chk-val,
    :root[data-theme="papal"] .gem-chk-item.ok .gem-chk-val { color: #059669; }
    :root[data-theme="light"] .gem-chk-item.missing .gem-chk-val,
    :root[data-theme="papal"] .gem-chk-item.missing .gem-chk-val { color: #DC2626; }
    :root[data-theme="light"] .gem-alert-err,
    :root[data-theme="papal"] .gem-alert-err {
      color: #B91C1C;
      background: rgba(220, 38, 38, 0.08);
    }
    :root[data-theme="light"] .gem-alert-warn,
    :root[data-theme="papal"] .gem-alert-warn {
      color: #92400E;
      border-color: rgba(217, 119, 6, 0.45);
      background: rgba(245, 158, 11, 0.10);
    }
    .gem-progress-wrap {
      margin-top: 8px;
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      color: var(--gem-ring);
      font-family: var(--font-mono);
    }
    .gem-spinner {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      border: 2px solid var(--gem-border);
      border-top-color: var(--gem-ring);
      animation: gem-spin 0.75s linear infinite;
      flex-shrink: 0;
    }
    @keyframes gem-spin {
      to { transform: rotate(360deg); }
    }
    .gem-install-btn[hidden],
    .gem-install-card[hidden] {
      display: none !important;
    }
    @media (display-mode: standalone), (display-mode: minimal-ui), (display-mode: window-controls-overlay), (display-mode: fullscreen) {
      .gem-install-btn,
      .gem-install-card {
        display: none !important;
      }
    }
    .gem-install-card {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--gem-ring);
      background: rgba(168, 199, 250, 0.08);
    }
    :root[data-theme="light"] .gem-install-card {
      background: rgba(11, 87, 208, 0.06);
    }
    :root[data-theme="papal"] .gem-install-card {
      background: rgba(234, 179, 8, 0.14);
    }
    .gem-install-copy {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .gem-install-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--gem-ink);
    }
    .gem-install-sub {
      font-size: 11.5px;
      color: var(--gem-muted);
      line-height: 1.35;
    }
    .gem-install-cta {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .gem-install-cta svg {
      width: 16px;
      height: 16px;
    }
    .gem-update-card[hidden],
    .gem-update-toast[hidden] {
      display: none !important;
    }
    .gem-update-card {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--gem-ring);
      background: rgba(168, 199, 250, 0.11);
    }
    :root[data-theme="light"] .gem-update-card {
      background: rgba(11, 87, 208, 0.08);
    }
    :root[data-theme="papal"] .gem-update-card {
      background: rgba(234, 179, 8, 0.18);
    }
    .gem-nav-row {
      position: relative;
    }
    .gem-settings-dot {
      position: absolute;
      top: 7px;
      right: 7px;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--primary);
      box-shadow: 0 0 0 2px var(--gem-sidebar);
      display: none;
    }
    .gem-nav-row.has-update .gem-settings-dot {
      display: block;
    }
    .gem-update-toast {
      position: fixed;
      right: 18px;
      bottom: 18px;
      z-index: 120;
      width: min(390px, calc(100vw - 24px));
      padding: 14px 16px;
      border-radius: 14px;
      background: var(--gem-sidebar);
      color: var(--gem-ink);
      border: 1px solid var(--gem-ring);
      box-shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
      font-family: var(--font-sans);
    }
    .gem-update-toast-title {
      font-size: 13.5px;
      font-weight: 600;
      color: var(--gem-ink);
    }
    .gem-update-toast-sub {
      margin-top: 3px;
      font-size: 12px;
      line-height: 1.4;
      color: var(--gem-muted);
    }
    .gem-update-toast-actions {
      margin-top: 11px;
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 8px;
    }
    .gem-btn-sm {
      height: var(--ui-btn-height, 36px);
      padding: 0 12px;
      font-size: 12.5px;
    }
    @media (max-width: 520px) {
      .gem-update-toast {
        left: 12px;
        right: 12px;
        bottom: 12px;
        width: auto;
      }
    }

    __CROSSPROBE_CSS__

    /* ── GOOGLE DARK & LIGHT THEME OVERRIDES FOR VIEWER CHROME ────────── */
    :root[data-theme="dark"] .cp-pane-left,
    :root[data-theme="dark"] .cp-pane-right,
    :root[data-theme="dark"] .cp-view {
      background: #131314;
      color: #E3E3E3;
    }
    :root[data-theme="dark"] .cp-view .cp-pane-head {
      background: #1E1F20;
      border-bottom-color: #3C4043;
      color: #E3E3E3;
    }
    :root[data-theme="dark"] .cp-view .cp-mini-btn {
      background: #282A2C;
      color: #E3E3E3;
      border-color: #444746;
    }
    :root[data-theme="dark"] .cp-view .cp-mini-btn:hover {
      background: #333537;
    }
    :root[data-theme="dark"] .cp-view .cp-mini-btn.active {
      background: #A8C7FA;
      color: #062E6F;
      border-color: #A8C7FA;
    }
    :root[data-theme="dark"] .cp-seg-group,
    :root[data-theme="dark"] .cp-seg-group .cp-mini-btn {
      border-color: #444746;
    }
    :root[data-theme="dark"] .cp-kc-sidebar {
      background: #1E1F20;
      color: #E3E3E3;
      border-color: #3C4043;
      scrollbar-color: #444746 #1E1F20;
    }
    :root[data-theme="dark"] .cp-kc-head,
    :root[data-theme="dark"] .cp-sch-subhead,
    :root[data-theme="dark"] .cp-kc-footer {
      background: #171819;
      border-color: #3C4043;
      color: #E3E3E3;
    }
    :root[data-theme="dark"] .cp-kc-sel-dark,
    :root[data-theme="dark"] .cp-prop-tbl {
      background: #131314;
      border-color: #3C4043;
    }
    :root[data-theme="dark"] .cp-prop-grp summary {
      background: #282A2C;
    }
    :root[data-theme="dark"] .cp-kc-layer-row.active {
      background: #0842A0;
      border-left-color: #A8C7FA;
    }
    :root[data-theme="dark"] .cp-kc-link-btn:hover,
    :root[data-theme="dark"] .cp-hint-btn:hover {
      background: #0B57D0;
      border-color: #A8C7FA;
    }

    :root[data-theme="light"] .cp-pane-left,
    :root[data-theme="light"] .cp-pane-right,
    :root[data-theme="light"] .cp-view {
      background: #FFFFFF;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-view .cp-pane-head {
      background: #F0F4F9;
      border-bottom: 1px solid #DADCE0;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-view .cp-layer-badge {
      color: #444746;
    }
    :root[data-theme="light"] .cp-view .cp-layer-swatch {
      border-color: rgba(31, 31, 31, 0.25);
    }
    :root[data-theme="light"] .cp-view .cp-mini-btn {
      background: #FFFFFF;
      color: #1F1F1F;
      border-color: #C4C7C5;
    }
    :root[data-theme="light"] .cp-view .cp-mini-btn:hover {
      background: #E9EEF6;
    }
    :root[data-theme="light"] .cp-view .cp-mini-btn.active {
      background: #0B57D0;
      color: #FFFFFF;
      border-color: #0B57D0;
    }
    :root[data-theme="light"] .cp-seg-group,
    :root[data-theme="light"] .cp-seg-group .cp-mini-btn {
      border-color: #C4C7C5;
    }
    :root[data-theme="light"] .cp-kc-sidebar {
      background: #F0F4F9;
      color: #1F1F1F;
      scrollbar-color: #C4C7C5 #F0F4F9;
    }
    :root[data-theme="light"] .cp-pane-left .cp-pane-body > .cp-kc-sidebar {
      border-right: 1px solid #DADCE0;
      border-left: none;
    }
    :root[data-theme="light"] .cp-pane-right .cp-pane-body > .cp-kc-sidebar {
      border-left: 1px solid #DADCE0;
      border-right: none;
    }
    :root[data-theme="light"] .cp-kc-head,
    :root[data-theme="light"] .cp-sch-subhead {
      background: #E9EEF6;
      border-color: #DADCE0;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-kc-close {
      background: #DADCE0;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-kc-close:hover {
      background: #C4C7C5;
    }
    :root[data-theme="light"] .cp-kc-layer-row:hover,
    :root[data-theme="light"] .cp-kc-obj-row:hover,
    :root[data-theme="light"] .cp-tree-root:hover,
    :root[data-theme="light"] .cp-tree-node:hover {
      background: #E1E7F0;
    }
    :root[data-theme="light"] .cp-kc-layer-row.active {
      background: #D3E3FD;
      border-left-color: #0B57D0;
      color: #041E49;
    }
    :root[data-theme="light"] .cp-kc-arrow {
      color: #0B57D0;
    }
    :root[data-theme="light"] .cp-kc-swatch {
      border-color: rgba(31, 31, 31, 0.2);
    }
    :root[data-theme="light"] .cp-kc-radios label,
    :root[data-theme="light"] .cp-kc-chk,
    :root[data-theme="light"] .cp-kc-filter-grid label {
      background: #FFFFFF;
      border-color: #747775;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-kc-radios label:hover,
    :root[data-theme="light"] .cp-kc-chk:hover,
    :root[data-theme="light"] .cp-kc-filter-grid label:hover {
      background: #E1E7F0;
      border-color: #5F6368;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-kc-radios label:has(input:checked),
    :root[data-theme="light"] .cp-kc-chk:has(input:checked),
    :root[data-theme="light"] .cp-kc-filter-grid label:has(input:checked) {
      background: #D3E3FD;
      border-color: #0B57D0;
      color: #041E49;
    }
    :root[data-theme="light"] .cp-kc-radios label:has(input:checked):hover,
    :root[data-theme="light"] .cp-kc-chk:has(input:checked):hover,
    :root[data-theme="light"] .cp-kc-filter-grid label:has(input:checked):hover {
      background: #C2D7FA;
      border-color: #0842A0;
      color: #041E49;
    }
    :root[data-theme="light"] .cp-kc-radios input,
    :root[data-theme="light"] .cp-kc-chk input,
    :root[data-theme="light"] .cp-kc-filter-grid input {
      accent-color: #0B57D0;
    }
    :root[data-theme="light"] .cp-kc-eye,
    :root[data-theme="light"] .cp-kc-obj-lbl,
    :root[data-theme="light"] .cp-kc-sec summary,
    :root[data-theme="light"] .cp-kc-sec-summary,
    :root[data-theme="light"] .cp-tree-root,
    :root[data-theme="light"] .cp-tree-node {
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-kc-opt-lbl,
    :root[data-theme="light"] .cp-prop-tbl td:first-child {
      color: #444746;
    }
    :root[data-theme="light"] .cp-kc-sec {
      border-top-color: #DADCE0;
    }
    :root[data-theme="light"] .cp-kc-sel-dark {
      background: #FFFFFF;
      color: #1F1F1F;
      border-color: #C4C7C5;
    }
    :root[data-theme="light"] .cp-prop-grp {
      border-bottom-color: #DADCE0;
    }
    :root[data-theme="light"] .cp-prop-grp summary {
      background: #E9EEF6;
      color: #1F1F1F;
    }
    :root[data-theme="light"] .cp-prop-tbl {
      background: #FFFFFF;
    }
    :root[data-theme="light"] .cp-prop-tbl td {
      border-top-color: #E9EEF6;
    }
    :root[data-theme="light"] .cp-prop-tbl td:last-child {
      color: #1F1F1F;
      border-left-color: #E9EEF6;
    }
    :root[data-theme="light"] .cp-kc-link-btn {
      background: #E9EEF6;
      color: #0B57D0;
      border-color: #C4C7C5;
    }
    :root[data-theme="light"] .cp-kc-link-btn:hover {
      background: #0B57D0;
      color: #FFFFFF;
      border-color: #0B57D0;
    }
    :root[data-theme="light"] .cp-sel-chip {
      background: #D3E3FD;
      border-color: #0B57D0;
      color: #041E49;
    }
    :root[data-theme="light"] .cp-sel-chip button {
      color: #041E49;
    }
    :root[data-theme="light"] .cp-tree-node.active {
      background: #D3E3FD;
      color: #041E49;
    }
    :root[data-theme="light"] .cp-tree-node.active .cp-tree-dot {
      background: #0B57D0;
    }
    :root[data-theme="light"] .cp-kc-footer {
      background: #F0F4F9;
      border-top-color: #DADCE0;
      color: #444746;
    }
    :root[data-theme="light"] .cp-3d-viewcube-wrap {
      --vc-home-bg: rgba(255, 255, 255, 0.9);
      --vc-home-fg: #374151;
      --vc-home-border: rgba(100, 116, 139, 0.34);
      --vc-home-hover-bg: #E0ECFF;
      --vc-home-hover-fg: #0B57D0;
      --vc-ring-bg: rgba(15, 23, 42, 0.08);
      --vc-ring-stroke: rgba(100, 116, 139, 0.32);
      --vc-ring-txt: #4B5563;
      --vc-wire: rgba(30, 41, 59, 0.48);
      --vc-txt: #1E293B;
      --vc-hover-fill: #60A5FA;
      --vc-active-fill: #3B82F6;
      --vc-tip-bg: rgba(255, 255, 255, 0.94);
      --vc-tip-fg: #1F2937;
      --vc-tip-border: rgba(148, 163, 184, 0.45);
    }
    :root[data-theme="light"] .cp-3d-viewcube-svg {
      filter: drop-shadow(0 2px 8px rgba(15, 23, 42, 0.16));
    }

    :root[data-theme="papal"] .cp-pane-left,
    :root[data-theme="papal"] .cp-pane-right,
    :root[data-theme="papal"] .cp-view {
      background: #FFF8D6;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-view .cp-pane-head {
      background: #FDE68A;
      border-bottom: 1px solid #EAB308;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-view .cp-layer-badge {
      color: #714E00;
    }
    :root[data-theme="papal"] .cp-view .cp-layer-swatch {
      border-color: rgba(43, 29, 0, 0.25);
    }
    :root[data-theme="papal"] .cp-view .cp-mini-btn {
      background: #FFFDF5;
      color: #2B1D00;
      border-color: #CA8A04;
    }
    :root[data-theme="papal"] .cp-view .cp-mini-btn:hover {
      background: #FCD34D;
    }
    :root[data-theme="papal"] .cp-view .cp-mini-btn.active {
      background: #FFD100;
      color: #2B1D00;
      border-color: #B45309;
    }
    :root[data-theme="papal"] .cp-seg-group,
    :root[data-theme="papal"] .cp-seg-group .cp-mini-btn {
      border-color: #CA8A04;
    }
    :root[data-theme="papal"] .cp-kc-sidebar {
      background: #FDE68A;
      color: #2B1D00;
      scrollbar-color: #CA8A04 #FDE68A;
    }
    :root[data-theme="papal"] .cp-pane-left .cp-pane-body > .cp-kc-sidebar {
      border-right: 1px solid #EAB308;
      border-left: none;
    }
    :root[data-theme="papal"] .cp-pane-right .cp-pane-body > .cp-kc-sidebar {
      border-left: 1px solid #EAB308;
      border-right: none;
    }
    :root[data-theme="papal"] .cp-kc-head,
    :root[data-theme="papal"] .cp-sch-subhead {
      background: #FCD34D;
      border-color: #EAB308;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-close {
      background: #EAB308;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-close:hover {
      background: #CA8A04;
      color: #FFFDF5;
    }
    :root[data-theme="papal"] .cp-kc-layer-row:hover,
    :root[data-theme="papal"] .cp-kc-obj-row:hover,
    :root[data-theme="papal"] .cp-tree-root:hover,
    :root[data-theme="papal"] .cp-tree-node:hover {
      background: #FCD34D;
    }
    :root[data-theme="papal"] .cp-kc-layer-row.active {
      background: #FEF08A;
      border-left-color: #B45309;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-arrow {
      color: #B45309;
    }
    :root[data-theme="papal"] .cp-kc-swatch {
      border-color: rgba(43, 29, 0, 0.25);
    }
    :root[data-theme="papal"] .cp-kc-radios label,
    :root[data-theme="papal"] .cp-kc-chk,
    :root[data-theme="papal"] .cp-kc-filter-grid label {
      background: #FFFDF5;
      border-color: #9A6700;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-radios label:hover,
    :root[data-theme="papal"] .cp-kc-chk:hover,
    :root[data-theme="papal"] .cp-kc-filter-grid label:hover {
      background: #FEF08A;
      border-color: #854D0E;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-radios label:has(input:checked),
    :root[data-theme="papal"] .cp-kc-chk:has(input:checked),
    :root[data-theme="papal"] .cp-kc-filter-grid label:has(input:checked) {
      background: #FCD34D;
      border-color: #78350F;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-radios label:has(input:checked):hover,
    :root[data-theme="papal"] .cp-kc-chk:has(input:checked):hover,
    :root[data-theme="papal"] .cp-kc-filter-grid label:has(input:checked):hover {
      background: #FBBF24;
      border-color: #78350F;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-radios input,
    :root[data-theme="papal"] .cp-kc-chk input,
    :root[data-theme="papal"] .cp-kc-filter-grid input {
      accent-color: #B45309;
    }
    :root[data-theme="papal"] .cp-kc-eye,
    :root[data-theme="papal"] .cp-kc-obj-lbl,
    :root[data-theme="papal"] .cp-kc-sec summary,
    :root[data-theme="papal"] .cp-kc-sec-summary,
    :root[data-theme="papal"] .cp-tree-root,
    :root[data-theme="papal"] .cp-tree-node {
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-kc-opt-lbl,
    :root[data-theme="papal"] .cp-prop-tbl td:first-child {
      color: #714E00;
    }
    :root[data-theme="papal"] .cp-kc-sec {
      border-top-color: #EAB308;
    }
    :root[data-theme="papal"] .cp-kc-sel-dark {
      background: #FFFDF5;
      color: #2B1D00;
      border-color: #CA8A04;
    }
    :root[data-theme="papal"] .cp-prop-grp {
      border-bottom-color: #EAB308;
    }
    :root[data-theme="papal"] .cp-prop-grp summary {
      background: #FCD34D;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-prop-tbl {
      background: #FFFDF5;
    }
    :root[data-theme="papal"] .cp-prop-tbl td {
      border-top-color: #FEF08A;
    }
    :root[data-theme="papal"] .cp-prop-tbl td:last-child {
      color: #2B1D00;
      border-left-color: #FEF08A;
    }
    :root[data-theme="papal"] .cp-kc-link-btn {
      background: #FEF08A;
      color: #92400E;
      border-color: #CA8A04;
    }
    :root[data-theme="papal"] .cp-kc-link-btn:hover {
      background: #FFD100;
      color: #2B1D00;
      border-color: #B45309;
    }
    :root[data-theme="papal"] .cp-sel-chip {
      background: #FEF08A;
      border-color: #B45309;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-sel-chip button {
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-tree-node.active {
      background: #FEF08A;
      color: #2B1D00;
    }
    :root[data-theme="papal"] .cp-tree-node.active .cp-tree-dot {
      background: #B45309;
    }
    :root[data-theme="papal"] .cp-kc-footer {
      background: #FDE68A;
      border-top-color: #EAB308;
      color: #714E00;
    }
    :root[data-theme="papal"] .cp-3d-viewcube-wrap {
      --vc-home-bg: rgba(255, 253, 245, 0.92);
      --vc-home-fg: #714E00;
      --vc-home-border: rgba(180, 83, 9, 0.36);
      --vc-home-hover-bg: #FCD34D;
      --vc-home-hover-fg: #2B1D00;
      --vc-ring-bg: rgba(146, 64, 14, 0.1);
      --vc-ring-stroke: rgba(180, 83, 9, 0.32);
      --vc-ring-txt: #714E00;
      --vc-wire: rgba(120, 53, 15, 0.5);
      --vc-txt: #2B1D00;
      --vc-hover-fill: #F59E0B;
      --vc-active-fill: #D97706;
      --vc-tip-bg: rgba(255, 251, 235, 0.95);
      --vc-tip-fg: #2B1D00;
      --vc-tip-border: rgba(202, 138, 4, 0.45);
    }
    :root[data-theme="papal"] .cp-3d-viewcube-svg {
      filter: drop-shadow(0 2px 8px rgba(120, 53, 15, 0.18));
    }
  </style>
</head>
<body class="cp-fullwidth">
<div class="gem-shell">
  <header class="gem-topbar" id="gem-topbar" aria-label="Viewer Toolbar">
    <button type="button" class="gem-topbar-menu-btn" id="gem-topbar-menu-btn" aria-label="Open sidebar" aria-expanded="false">
      <svg class="gem-logo-svg" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="xprobe-reticle-grad-top" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="var(--xp-c1)" />
            <stop offset="50%" stop-color="var(--xp-c2)" />
            <stop offset="100%" stop-color="var(--xp-c3)" />
          </linearGradient>
        </defs>
        <path d="M4.5 11V7.2L7.2 4.5H11" stroke="var(--xp-c1)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M21 4.5H24.8L27.5 7.2V11" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M27.5 21V24.8L24.8 27.5H21" stroke="var(--xp-c3)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M11 27.5H7.2L4.5 24.8V21" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M16 4.5V9M16 23V27.5M4.5 16H9M23 16H27.5" stroke="var(--xp-tick)" stroke-width="2" stroke-linecap="round" />
        <path fill-rule="evenodd" clip-rule="evenodd" d="M16 11.2A4.8 4.8 0 1 0 16 20.8A4.8 4.8 0 1 0 16 11.2ZM16 14.2A1.8 1.8 0 1 1 16 17.8A1.8 1.8 0 1 1 16 14.2Z" fill="url(#xprobe-reticle-grad-top)" />
      </svg>
    </button>

    <div class="gem-topbar-mode-wrap" id="gem-topbar-mode-wrap">
      <button type="button" class="gem-topbar-mode-btn" id="gem-topbar-mode-btn" aria-haspopup="menu" aria-expanded="false" aria-label="xprobe Cross-probe, change visualization mode">
        <span class="gem-topbar-title xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>
        <span class="gem-topbar-mode-label" id="gem-topbar-mode-label">Cross-probe</span>
        <!-- Google Material Icons: arrow_drop_down -->
        <svg class="gem-topbar-caret" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M7 10l5 5 5-5z" />
        </svg>
      </button>
      <div class="gem-topbar-popup" id="gem-topbar-mode-popup" role="menu" aria-label="Visualization mode">
        <button type="button" class="gem-topbar-popup-item selected" id="gem-mode-opt-split" data-topbar-mode="split" role="menuitemradio" aria-checked="true">
          <span class="gem-topbar-popup-ico gem-topbar-popup-check" aria-hidden="true">
            <!-- Google Material Icons: check -->
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>
          </span>
          <span class="gem-topbar-split-row">
            <span>Cross-probe</span>
            <span class="gem-ver-badge gem-split-badge" id="gem-topbar-split-badge">SCH • PCB</span>
          </span>
        </button>
        <div class="gem-topbar-popup-divider" role="separator" aria-hidden="true"></div>
        <button type="button" class="gem-topbar-popup-item" id="gem-mode-opt-sch" data-topbar-mode="sch" role="menuitemradio" aria-checked="false">
          <span class="gem-topbar-popup-ico gem-topbar-popup-check" aria-hidden="true">
            <!-- Google Material Icons: check -->
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>
          </span>
          <span>Schematic</span>
        </button>
        <button type="button" class="gem-topbar-popup-item" id="gem-mode-opt-pcb" data-topbar-mode="pcb" role="menuitemradio" aria-checked="false">
          <span class="gem-topbar-popup-ico gem-topbar-popup-check" aria-hidden="true">
            <!-- Google Material Icons: check -->
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>
          </span>
          <span>PCB layout</span>
        </button>
        <button type="button" class="gem-topbar-popup-item" id="gem-mode-opt-3d" data-topbar-mode="3d" role="menuitemradio" aria-checked="false">
          <span class="gem-topbar-popup-ico gem-topbar-popup-check" aria-hidden="true">
            <!-- Google Material Icons: check -->
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>
          </span>
          <span>3D model</span>
        </button>
        <button type="button" class="gem-topbar-popup-item" id="gem-mode-opt-ar" data-topbar-mode="ar" role="menuitemradio" aria-checked="false">
          <span class="gem-topbar-popup-ico gem-topbar-popup-check" aria-hidden="true">
            <!-- Google Material Icons: check -->
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>
          </span>
          <span>Live AR view</span>
        </button>
      </div>
    </div>

    <div class="gem-topbar-actions">
      <button type="button" class="gem-topbar-add-btn" id="gem-topbar-add-btn" aria-label="Add files" title="Add files (A)">
        <!-- Google Material Icons: add -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z" />
        </svg>
      </button>

      <div class="gem-topbar-more-wrap" id="gem-topbar-more-wrap">
        <button type="button" class="gem-topbar-more-btn" id="gem-topbar-more-btn" aria-haspopup="menu" aria-expanded="false" aria-label="More">
          <!-- Google Material Icons: more_vert -->
          <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z" />
          </svg>
        </button>
        <div class="gem-topbar-popup gem-topbar-popup-right" id="gem-topbar-more-popup" role="menu" aria-label="More">
          <button type="button" class="gem-topbar-popup-item" id="gem-more-howto-btn" role="menuitem">
            <span class="gem-topbar-popup-ico" aria-hidden="true">
              <!-- Google Material Icons: info (outlined) -->
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M11 7h2v2h-2V7zm0 4h2v6h-2v-6zm1-9C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" />
              </svg>
            </span>
            <span>How to use</span>
          </button>
          <button type="button" class="gem-topbar-popup-item" id="gem-more-terms-btn" role="menuitem">
            <span class="gem-topbar-popup-ico" aria-hidden="true">
              <!-- Google Material Icons: policy (outlined) -->
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm7 10c0 4.52-2.98 8.69-7 9.93-4.02-1.24-7-5.41-7-9.93V6.3l7-3.11 7 3.11V11z" />
                <path d="M12 7.5a3.5 3.5 0 1 0 2.09 6.31l2.2 2.2 1.21-1.21-2.2-2.2A3.5 3.5 0 0 0 12 7.5zm0 5.2a1.7 1.7 0 1 1 0-3.4 1.7 1.7 0 0 1 0 3.4z" />
              </svg>
            </span>
            <span>Terms of use</span>
          </button>
        </div>
      </div>
    </div>
  </header>

  <div class="gem-sidebar-backdrop" id="gem-sidebar-backdrop" aria-hidden="true"></div>

  <aside class="gem-sidebar" id="gem-sidebar" aria-label="Viewer Navigation">
    <div class="gem-top">
      <a class="gem-brand-link" id="gem-brand-link" role="button" tabindex="0" aria-label="Open sidebar" aria-expanded="false">
        <span class="gem-logo-box">
          <svg class="gem-logo-svg" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <defs>
              <linearGradient id="xprobe-reticle-grad" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="var(--xp-c1)" />
                <stop offset="50%" stop-color="var(--xp-c2)" />
                <stop offset="100%" stop-color="var(--xp-c3)" />
              </linearGradient>
            </defs>
            <!-- Chamfered precision reticle brackets -->
            <path d="M4.5 11V7.2L7.2 4.5H11" stroke="var(--xp-c1)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
            <path d="M21 4.5H24.8L27.5 7.2V11" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
            <path d="M27.5 21V24.8L24.8 27.5H21" stroke="var(--xp-c3)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
            <path d="M11 27.5H7.2L4.5 24.8V21" stroke="var(--xp-c2)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
            <!-- Orthogonal probe crosshair ticks -->
            <path d="M16 4.5V9M16 23V27.5M4.5 16H9M23 16H27.5" stroke="var(--xp-tick)" stroke-width="2" stroke-linecap="round" />
            <!-- Central locked target via / SMD pad (true hollow ring) -->
            <path fill-rule="evenodd" clip-rule="evenodd" d="M16 11.2A4.8 4.8 0 1 0 16 20.8A4.8 4.8 0 1 0 16 11.2ZM16 14.2A1.8 1.8 0 1 1 16 17.8A1.8 1.8 0 1 1 16 14.2Z" fill="url(#xprobe-reticle-grad)" />
          </svg>
        </span>
        <span class="gem-brand-title"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>
        <span class="gem-logo-tooltip" id="gem-logo-tooltip">Open sidebar</span>
      </a>
      <div class="gem-top-actions">
        <button type="button" class="gem-top-btn gem-search-top-btn" id="gem-search-btn-top" aria-label="Search items">
          <!-- Google Material Icons: search -->
          <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z" />
          </svg>
          <span class="gem-tip" id="gem-search-tip-top">Search items</span>
        </button>
        <button type="button" class="gem-top-btn gem-collapse-btn" id="gem-collapse-btn" aria-label="Close sidebar">
          <!-- Google Material Symbols: left_panel_open (default) / left_panel_close (hover) -->
          <svg class="gem-collapse-ico-default" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="4" y="4" width="16" height="16" rx="3.5" />
            <line x1="8.5" y1="8" x2="8.5" y2="16" />
          </svg>
          <svg class="gem-collapse-ico-hover" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="4" y="4" width="16" height="16" rx="3.5" />
            <line x1="8.5" y1="8" x2="8.5" y2="16" />
            <polyline points="14.5 9.5 11.8 12 14.5 14.5" />
          </svg>
          <span class="gem-tip">Close sidebar</span>
        </button>
      </div>
    </div>

    <!-- Navigation: Add new files | divider | How to use, Cross-probe | divider | Schematic, PCB layout, 3D model, Live AR view (+ Search in collapsed state) -->
    <div class="gem-view-nav" role="group" aria-label="Viewer navigation">
      <button type="button" class="gem-nav-row" id="gem-add-files-btn" aria-label="Add files" aria-keyshortcuts="a">
        <!-- Google Material Icons: add -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z" />
        </svg>
        <span class="gem-nav-label">Add files</span>
        <span class="gem-tip" id="gem-add-files-tip">Add files</span>
      </button>
      <div class="gem-nav-divider" role="separator" aria-hidden="true"></div>
      <button type="button" class="gem-nav-row" id="gem-howto-btn" aria-label="How to use">
        <!-- Google Material Icons: info (outlined) -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M11 7h2v2h-2V7zm0 4h2v6h-2v-6zm1-9C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" />
        </svg>
        <span class="gem-nav-label">How to use</span>
        <span class="gem-tip">How to use</span>
      </button>
      <button type="button" class="gem-nav-row active" id="gem-view-split" data-view-mode="split" aria-label="Cross-probe SCH • PCB" aria-pressed="true">
        <!-- Material Icons: vertical_split -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M3 15h8v-2H3v2zm0 4h8v-2H3v2zm0-8h8V9H3v2zm0-6v2h8V5H3zm10 0h8v14h-8V5z" />
        </svg>
        <span class="gem-nav-label">
          <span>Cross-probe</span>
          <span class="gem-ver-badge gem-split-badge" id="gem-sidebar-split-badge">SCH • PCB</span>
        </span>
        <span class="gem-tip" id="gem-view-split-tip">Cross-probe (SCH • PCB)</span>
      </button>
      <div class="gem-nav-divider" role="separator" aria-hidden="true"></div>
      <button type="button" class="gem-nav-row" id="gem-view-sch" data-view-mode="sch" aria-label="Schematic" aria-pressed="false">
        <!-- Material Icons: design_services -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M16.24 11.51l1.57-1.57-3.75-3.75-1.57 1.57-4.14-4.13c-.78-.78-2.05-.78-2.83 0l-1.9 1.9c-.78.78-.78 2.05 0 2.83l4.13 4.13L3 17.25V21h3.75l4.76-4.76 4.13 4.13c.95.95 2.23.6 2.83 0l1.9-1.9c.78-.78.78-2.05 0-2.83l-4.13-4.13zm-7.06-2.44L5.04 4.94l1.9-1.9 4.13 4.13-1.89 1.9zm10.8 9.91l-1.9 1.9-4.13-4.13 1.9-1.9 4.13 4.13z" />
        </svg>
        <span class="gem-nav-label">Schematic</span>
        <span class="gem-tip">Schematic</span>
      </button>
      <button type="button" class="gem-nav-row" id="gem-view-pcb" data-view-mode="pcb" aria-label="PCB layout" aria-pressed="false">
        <!-- Material Icons: memory -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M15 9H9v6h6V9zm-2 4h-2v-2h2v2zm8-2V9h-2V7c0-1.1-.9-2-2-2h-2V3h-2v2h-2V3H9v2H7c-1.1 0-2 .9-2 2v2H3v2h2v2H3v2h2v2c0 1.1.9 2 2 2h2v2h2v-2h2v2h2v-2h2c1.1 0 2-.9 2-2v-2h2v-2h-2v-2h2zm-4 6H7V7h10v10z" />
        </svg>
        <span class="gem-nav-label">PCB layout</span>
        <span class="gem-tip">PCB layout</span>
      </button>
      <button type="button" class="gem-nav-row" id="gem-view-3d" data-view-mode="3d" aria-label="3D model" aria-pressed="false">
        <!-- Google Material Symbols: 3d -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M5 20c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2h14c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H5zm0-2h14V6H5v12zm1.75-2.5H10c.69 0 1.25-.56 1.25-1.25v-1c0-.55-.35-1.02-.85-1.25.5-.23.85-.7.85-1.25v-1c0-.69-.56-1.25-1.25-1.25H6.75V10h3v1.25h-2v1.5h2V14h-3v1.5zm6 0h3c.83 0 1.5-.67 1.5-1.5v-4c0-.83-.67-1.5-1.5-1.5h-3v7zm1.5-1.5v-4h1.5v4h-1.5z" />
        </svg>
        <span class="gem-nav-label">3D model</span>
        <span class="gem-tip">3D model</span>
      </button>
      <button type="button" class="gem-nav-row" id="gem-view-ar" data-view-mode="ar" aria-label="Live AR view" aria-pressed="false">
        <!-- Google Material Icons: view_in_ar -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M18.25 7.6l-5.5-3.18c-.46-.27-1.04-.27-1.5 0L5.75 7.6c-.46.27-.75.76-.75 1.3v6.35c0 .54.29 1.03.75 1.3l5.5 3.18c.46.27 1.04.27 1.5 0l5.5-3.18c.46-.27.75-.76.75-1.3V8.9c0-.54-.29-1.03-.75-1.3zM7 14.96v-4.62l4 2.32v4.61l-4-2.31zm5-4.03L8 8.61l4-2.31 4 2.31-4 2.32zm1 6.34v-4.61l4-2.32v4.62l-4 2.31zM3 4c0-.55.45-1 1-1h2V1H4C2.35 1 1 2.35 1 4v2h2V4zm1 17c-.55 0-1-.45-1-1v-2H1v2c0 1.65 1.35 3 3 3h2v-2H4zm16-20h-2v2h2c.55 0 1 .45 1 1v2h2V4c0-1.65-1.35-3-3-3zm1 19c0 .55-.45 1-1 1h-2v2h2c1.65 0 3-1.35 3-3v-2h-2v2z" />
        </svg>
        <span class="gem-nav-label">Live AR view</span>
        <span class="gem-tip">Live AR view</span>
      </button>
      <!-- Collapsed Search Icon (below Live AR view; moves to top row when expanded) -->
      <button type="button" class="gem-search-collapsed-btn" id="gem-search-btn" aria-label="Search items">
        <!-- Google Material Icons: search -->
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z" />
        </svg>
        <span class="gem-tip" id="gem-search-tip-collapsed">Search items</span>
      </button>
    </div>

    <div class="gem-spacer"></div>

    <!-- Bottom Install & Settings -->
    <div class="gem-bottom">
      <button type="button" class="gem-nav-row gem-install-btn" id="gem-install-btn" aria-label="Install app">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="2" y="3" width="20" height="14" rx="2" />
          <line x1="8" y1="21" x2="16" y2="21" />
          <line x1="12" y1="17" x2="12" y2="21" />
          <path d="M12 6v6m0 0-2.5-2.5M12 12l2.5-2.5" />
        </svg>
        <span class="gem-nav-label">Install app</span>
        <span class="gem-tip">Install app</span>
      </button>
      <button type="button" class="gem-nav-row" id="gem-settings-btn" aria-label="Settings">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="3" />
          <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.4 1.13.11.02.22.03.33.03H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
        </svg>
        <span class="gem-settings-dot" aria-hidden="true"></span>
        <span class="gem-nav-label">Settings</span>
        <span class="gem-tip">Settings</span>
      </button>
    </div>
  </aside>

  <main class="wrap gem-main">
__CROSSPROBE_PANEL_HTML__
  </main>
</div>

<!-- Add files Modal -->
<div class="gem-modal-backdrop" id="gem-add-files-modal" role="dialog" aria-modal="true" aria-labelledby="gem-add-files-title">
  <div class="gem-modal">
    <div class="gem-modal-head">
      <h2 class="gem-modal-title" id="gem-add-files-title">Add files</h2>
      <button type="button" class="gem-modal-x" id="gem-add-files-x" aria-label="Close add files">×</button>
    </div>
    <div class="gem-modal-body">
      <div class="gem-add-files-section">
        <span class="gem-field-lbl" id="gem-files-lbl">Design files (VisECAD CCZ, SCH, PCB, BOM, Netlist, or 3D model)</span>
        <div class="gem-dropzone" id="gem-dropzone" role="button" tabindex="0" aria-describedby="gem-files-lbl" title="Drag and drop VisECAD (.ccz), Generic (SCH PDF, PCB output, BOM, Netlist), or optional 3D model files here, or click to select files">
          <span class="gem-dropzone-badge" id="gem-dropzone-badge" aria-hidden="true">
            <svg id="gem-dropzone-icon-upload" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="12" y1="18" x2="12" y2="12" />
              <polyline points="9 15 12 12 15 15" />
            </svg>
            <svg id="gem-dropzone-icon-ready" viewBox="0 0 24 24" fill="currentColor" hidden>
              <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.9-4.9 1.4 1.4z" />
            </svg>
          </span>
          <div class="gem-dropzone-copy">
            <div class="gem-dropzone-title" id="gem-dropzone-title">Drag and drop design files here, or click to select files</div>
            <div class="gem-dropzone-sub" id="gem-dropzone-sub">Full cross-probe or single mode: SCH, PCB, or 3D (.ccz, PDF, PCB output, optional 3D model)</div>
          </div>
          <input type="file" id="gem-files-input" multiple accept=".ccz,.cc,.cce,.pdf,.tgz,.gz,.tar,.odb,.zip,.xml,.cvg,.cad,.gcd,.gbr,.ger,.gtl,.gbl,.gts,.gbs,.gto,.gbo,.gtp,.gbp,.gko,.gml,.gm1,.gm2,.gm3,.g1,.g2,.g3,.g4,.drl,.xln,.exc,.pos,.cpl,.csv,.xlsx,.edn,.edf,.net,.frp,.asc,.txt,.tel,.d356,.356,.ipc,.glb,.gltf,.step,.stp,.stpz,.stl,.ply,.wrl,.vrml,.brep,.brp,.xao,.emn,.emp,.u3d" hidden />
        </div>
        <div class="gem-folder-status" id="gem-folder-status">
          <strong>Compatible file sets</strong> (add together or one after the other):
          <div class="gem-hint-modes">
            <div>&bull; <strong>VisECAD:</strong> <code>*_SCH.ccz</code> + <code>*_PCB.ccz</code> for Cross-probe, or one <code>*.ccz</code> file <em>(3D model is optional)</em>.</div>
            <div>&bull; <strong>Generic:</strong> Schematic <code>.pdf</code> + PCB output file for Cross-probe <em>(BOM, netlist, and 3D model are optional)</em>, or SCH or PCB only.</div>
            <div>&bull; <strong>3D model <em>(optional)</em>:</strong> <code>.glb</code>, <code>.gltf</code>, <code>.step</code>, <code>.stpz</code>, <code>.u3d</code>, <code>3D .pdf</code>, <code>.wrl</code>, <code>.ply</code>, <code>.stl</code>, <code>.brep</code>, <code>.xao</code>, <code>.emn/.emp</code> (alone or with SCH/PCB).</div>
          </div>
        </div>
      </div>

      <div class="gem-credits">
        <span class="gem-credits-block">
          <span class="gem-ver-badge">v__APP_VERSION__</span>
        </span>
        <span class="gem-credits-block">
          <button type="button" class="gem-credits-link" id="gem-terms-btn">Terms of use</button>
        </span>
        <span class="gem-credits-block gem-credits-owner"><span>2026 @ <a class="gem-credits-mail" href="mailto:contact@jackdojade.top">Viktar Hryhoryeu</a></span></span>
        <span class="gem-credits-block">
          <a class="gem-buycoffee-link" href="https://buycoffee.to/jackdojade" target="_blank" rel="noopener noreferrer" aria-label="Buy a coffee for jackdojade at buycoffee.to">
            <img class="gem-buycoffee-img gem-buycoffee-light" src="./icons/buycoffee-primary--en.png" alt="Buy a coffee for jackdojade at buycoffee.to">
            <img class="gem-buycoffee-img gem-buycoffee-dark" src="./icons/buycoffee-white--en.png" alt="Buy a coffee for jackdojade at buycoffee.to">
          </a>
        </span>
      </div>
    </div>
  </div>
</div>

<!-- Settings Modal -->
<div class="gem-modal-backdrop" id="gem-settings-modal" role="dialog" aria-modal="true" aria-labelledby="gem-settings-title">
  <div class="gem-modal">
    <div class="gem-modal-head">
      <h2 class="gem-modal-title" id="gem-settings-title">Settings</h2>
      <button type="button" class="gem-modal-x" id="gem-settings-x" aria-label="Close settings">×</button>
    </div>
    <div class="gem-modal-body">
      <div class="gem-update-card" id="gem-update-card" hidden>
        <div class="gem-install-copy">
          <span class="gem-install-title" id="gem-modal-update-title">Update available</span>
          <span class="gem-install-sub" id="gem-modal-update-sub">A new version is available to install.</span>
        </div>
        <button type="button" class="gem-btn gem-btn-primary gem-install-cta" id="gem-modal-update-btn">
          Install update
        </button>
      </div>

      <div class="gem-install-card" id="gem-install-card">
        <div class="gem-install-copy">
          <span class="gem-install-title">Offline app</span>
          <span class="gem-install-sub" id="gem-install-hint">Install <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> one time to open it from your desktop and use it offline.</span>
        </div>
        <button type="button" class="gem-btn gem-btn-primary gem-install-cta" id="gem-modal-install-btn">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="2" y="3" width="20" height="14" rx="2" />
            <line x1="8" y1="21" x2="16" y2="21" />
            <line x1="12" y1="17" x2="12" y2="21" />
            <path d="M12 6v6m0 0-2.5-2.5M12 12l2.5-2.5" />
          </svg>
          Install app
        </button>
      </div>

      <div class="gem-shortcuts-group">
        <span class="gem-field-lbl" id="gem-shortcuts-lbl">Single-key shortcuts</span>
        <div class="gem-seg" id="gem-shortcuts-seg" role="group" aria-labelledby="gem-shortcuts-lbl">
          <button type="button" class="gem-seg-btn active" id="gem-shortcuts-standard" data-gem-shortcuts="standard" aria-pressed="true">Standard</button>
          <button type="button" class="gem-seg-btn" id="gem-shortcuts-altshift" data-gem-shortcuts="alt-shift" aria-pressed="false" tabindex="-1">Alt+Shift</button>
          <button type="button" class="gem-seg-btn" id="gem-shortcuts-off" data-gem-shortcuts="off" aria-pressed="false" tabindex="-1">Off</button>
        </div>
      </div>

      <div class="gem-updates-group" id="gem-updates-group" hidden>
        <span class="gem-field-lbl" id="gem-auto-update-lbl">Automatic update checks</span>
        <div class="gem-updates-row">
          <div class="gem-seg" id="gem-auto-update-seg" role="group" aria-labelledby="gem-auto-update-lbl">
            <button type="button" class="gem-seg-btn active" id="gem-auto-update-on" data-gem-auto-update="on" aria-pressed="true">On</button>
            <button type="button" class="gem-seg-btn" id="gem-auto-update-off" data-gem-auto-update="off" aria-pressed="false" tabindex="-1">Off</button>
          </div>
          <button type="button" class="gem-btn gem-update-check-btn" id="gem-check-update-btn" aria-label="Check for app updates now">Check now</button>
        </div>
        <div class="gem-update-check-status" id="gem-update-check-status" role="status" aria-live="polite"></div>
      </div>

      <div class="gem-controls-row">
        <div class="gem-theme-group">
          <span class="gem-field-lbl">Theme</span>
          <div class="gem-seg" id="gem-theme-seg" role="group" aria-label="Theme mode">
            <button type="button" class="gem-seg-btn active" id="gem-theme-auto" data-gem-theme="auto" aria-pressed="true">◐ Auto</button>
            <button type="button" class="gem-seg-btn" id="gem-theme-light" data-gem-theme="light" aria-pressed="false" tabindex="-1">☀ Light</button>
            <button type="button" class="gem-seg-btn" id="gem-theme-dark" data-gem-theme="dark" aria-pressed="false" tabindex="-1">☾ Dark</button>
          </div>
        </div>

        <div class="gem-clear-group">
          <span class="gem-field-lbl" title="xprobe processes files locally in browser memory and does not upload them.">Local memory &middot; No upload</span>
          <button type="button" class="gem-btn gem-clear-btn" id="gem-clear-data-btn" title="Clear loaded files, session data, active AR camera stream, and local browser storage and caches">Clear Local Data</button>
        </div>
      </div>
      <div class="gem-clear-status" id="gem-clear-data-status" role="status" aria-live="polite">
        Removes browser storage, caches, Service Workers, and active Live AR camera streams. Desktop apps also keep data in a folder on your device:<br />
        &bull; Windows: <code>%LOCALAPPDATA%\xprobe\profile</code> (reset with <strong>xprobe (Reset Profile)</strong>)<br />
        &bull; Linux: <code>~/.local/share/xprobe/profile</code> (reset with <code>launch.sh --reset-profile</code>)<br />
        &bull; macOS <code>WKWebView</code>: <code>~/Library/WebKit/top.jackdojade.xprobe</code>, <code>~/Library/Caches/top.jackdojade.xprobe</code>, and <code>~/Library/HTTPStorages/top.jackdojade.xprobe</code> (reset with <code>~/Applications/xprobe.app/Contents/Resources/reset-profile.sh</code>)
      </div>
    </div>
  </div>
</div>

<!-- Target Generators Modal -->
<div class="gem-modal-backdrop" id="gem-ar-setup-modal" role="dialog" aria-modal="true" aria-labelledby="gem-ar-setup-title">
  <div class="gem-modal ar-setup-modal">
    <div class="gem-modal-head">
      <h2 class="gem-modal-title" id="gem-ar-setup-title">Target Generators</h2>
      <button type="button" class="gem-modal-x" id="gem-ar-setup-x" aria-label="Close Target Generators">&times;</button>
    </div>

    <!-- Target Generators (independent OpenCV.js implementation; workflow reference: arucogrid.com) -->
    <div class="ar-setup-pane active" id="ar-setup-pane-targets">
      <div class="ar-gen-grid">
        <div class="ar-gen-controls">
          <div class="ar-gen-group span-2">
            <div class="ar-gen-group-title">Board Type</div>
            <div class="ar-board-type-row">
              <div class="gem-seg ar-gen-type-seg" id="ar-gen-type" role="group" aria-label="Board type">
                <button type="button" class="gem-seg-btn active" data-board-type="aruco" aria-pressed="true" title="ArUco Grid (Target)">ArUco Grid</button>
                <button type="button" class="gem-seg-btn" data-board-type="charuco" aria-pressed="false" title="ChArUco Grid (Calibration)">ChArUco Grid</button>
              </div>
              <button type="button" class="ar-sb-btn" id="ar-gen-reset-defaults">Load default values</button>
            </div>
          </div>

          <div class="ar-gen-group">
            <div class="ar-gen-group-title">Geometry</div>
            <div class="ar-field">
              <label for="ar-gen-cols">Columns</label>
              <input type="number" id="ar-gen-cols" min="2" max="20" step="1" value="6" />
            </div>
            <div class="ar-field">
              <label for="ar-gen-rows">Rows</label>
              <input type="number" id="ar-gen-rows" min="2" max="20" step="1" value="4" />
            </div>
            <div class="ar-field" id="ar-gen-square-row" hidden>
              <label for="ar-gen-square">Square, mm <span class="ar-info-tip" data-tip="Width of each checkerboard square in millimeters. Recommended benchtop size: 25 to 30 mm.">i</span></label>
              <input type="number" id="ar-gen-square" min="8" max="120" step="0.5" value="28" />
            </div>
            <div class="ar-field">
              <label for="ar-gen-marker">Marker, mm <span class="ar-info-tip" data-tip="Edge length of each ArUco marker in millimeters. Use 70% to 75% of square width for ChArUco, or 20 to 25 mm for ArUco Grid.">i</span></label>
              <input type="number" id="ar-gen-marker" min="4" max="100" step="0.5" value="22" />
            </div>
            <div class="ar-field" id="ar-gen-sep-row">
              <label for="ar-gen-sep">Separation, mm <span class="ar-info-tip" data-tip="White space between adjacent markers in millimeters. A space of 25% to 30% of marker width (for example, 6 mm) prevents marker overlap at large angles.">i</span></label>
              <input type="number" id="ar-gen-sep" min="1" max="80" step="0.5" value="6" />
            </div>
          </div>

          <div class="ar-gen-group">
            <div class="ar-gen-group-title">Markers</div>
            <div class="ar-field">
              <label for="ar-gen-dict">Dictionary <span class="ar-info-tip" data-tip="OpenCV marker bit-matrix group. DICT_5X5_100 gives good error correction and a good detection distance on dense PCBs.">i</span></label>
              <select id="ar-gen-dict" class="ar-wide-sel"></select>
            </div>
            <div class="ar-field">
              <label for="ar-gen-startid">Start ID <span class="ar-info-tip" data-tip="ID number for the first marker on the sheet. Increase Start ID (for example, 100) to print a second sheet for the bottom side.">i</span></label>
              <input type="number" id="ar-gen-startid" min="0" max="999" step="1" value="0" />
            </div>
            <div class="ar-field">
              <label for="ar-gen-margin">Margin, mm <span class="ar-info-tip" data-tip="Minimum empty border around the paper edge in millimeters. A 13 mm border keeps the scale ruler and labels inside printer limits at 100% scale.">i</span></label>
              <input type="number" id="ar-gen-margin" min="0" max="40" step="1" value="13" />
            </div>
          </div>

          <div class="ar-gen-group">
            <div class="ar-gen-group-title">Page</div>
            <div class="ar-field">
              <label for="ar-gen-page">Page dimensions</label>
              <select id="ar-gen-page" class="ar-wide-sel"></select>
            </div>
            <div class="ar-field">
              <label for="ar-gen-border">Border bits <span class="ar-info-tip" data-tip="Width of the black border around each marker in cells. The default value is 1. If you change this value, set the same value in the detector.">i</span></label>
              <input type="number" id="ar-gen-border" min="1" max="3" step="1" value="1" />
            </div>
          </div>

          <div class="ar-gen-group" id="ar-gen-extras-group">
            <div class="ar-gen-group-title">More Sheet Items</div>
            <div class="ar-field">
              <label for="ar-gen-idpt">ID label, pt</label>
              <input type="number" id="ar-gen-idpt" min="0" max="18" step="1" value="6" />
            </div>
            <div class="ar-field">
              <label for="ar-gen-cutmarks">Cut marks</label>
              <input type="checkbox" id="ar-gen-cutmarks" checked />
            </div>
          </div>
        </div>

        <div class="ar-gen-preview-col">
          <div class="ar-gen-preview-bar">
            <div class="gem-seg ar-gen-fit-seg" id="ar-gen-preview-mode" role="group" aria-label="Preview scale">
              <button type="button" class="gem-seg-btn active" data-preview-mode="fit">Fit page</button>
              <button type="button" class="gem-seg-btn" data-preview-mode="actual">Actual dimensions</button>
            </div>
            <button type="button" class="gem-btn gem-btn-primary" id="ar-gen-save-pdf">Save PDF</button>
          </div>
          <div class="ar-gen-stage" id="ar-gen-stage">
            <canvas id="ar-gen-canvas"></canvas>
          </div>
          <div class="ar-gen-meta">
            <span id="ar-gen-dims">Board: —</span>
            <span id="ar-gen-status">Print at 100% scale (Actual Size / No Scaling) on white matte paper.</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- Terms of Use Modal -->
<div class="gem-modal-backdrop" id="gem-terms-modal" role="dialog" aria-modal="true" aria-labelledby="gem-terms-title">
  <div class="gem-modal">
    <div class="gem-modal-head">
      <h2 class="gem-modal-title" id="gem-terms-title">Terms of Use</h2>
      <button type="button" class="gem-modal-x" id="gem-terms-x" aria-label="Close terms of use">&times;</button>
    </div>
    <div class="gem-terms-body">
      <h3>1. Operator and Jurisdiction</h3>
      <p><strong>Viktar Hryhoryeu</strong> (a private individual in Poland, with no registered business entity) makes and operates <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> on a non-commercial basis. This non-commercial operation applies only to the author&apos;s hosting and maintenance of the project. It does not restrict your rights to use, modify, or redistribute the software (including for commercial purposes) with the Apache License, Version 2.0 (refer to Section 6). The laws of Poland and applicable European Union rules control these terms.</p>
      <h3>2. Local Processing, Storage, and Privacy</h3>
      <p><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> parses all opened files (schematics, PCB files, BOM files, netlists, and 3D models) only in the temporary memory (RAM) on your device. <strong><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> does not send or upload your files to a remote server.</strong> Live AR camera frames stay in local memory. <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> does not record or transmit camera frames. When necessary for speed, <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> can keep data in isolated local storage (Origin Private File System, OPFS). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> erases OPFS data when you exit or open a new design.</p>
      <p>For your convenience, <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> keeps only these preferences in browser <code>localStorage</code> on your device:</p>
      <p>&bull; UI theme (<code>sch_odb_viewer_theme_v1</code>), keyboard shortcut mode preference (<code>sch_odb_viewer_shortcut_mode_v1</code>), and automatic update check preference (<code>sch_odb_viewer_auto_update_v1</code>). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> keeps these values until you change them or erase local data.<br />
      &bull; Live AR camera selection (<code>xprobe_ar_camera_id_v1</code>). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> keeps this value for a maximum of 30 days.<br />
      &bull; Live AR ArUco and ChArUco target settings (<code>xprobe_ar_cfg_aruco_v1</code>, <code>xprobe_ar_cfg_charuco_v1</code>) and per-camera lens calibration (<code>xprobe_ar_calib_v1_*</code>). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> keeps these values for a maximum of 90 days.</p>
      <p><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> automatically removes expired AR entries at startup or read. Temporary session data (saved PCB viewports and Live AR board alignment) stays only in tab-scoped browser <code>sessionStorage</code>. The browser discards it when the tab closes.</p>
      <p>You can erase all local browser data through <strong>Settings &rarr; Clear Local Data</strong>. This task does these steps:</p>
      <p>&bull; Stops active Live AR camera streams.<br />
      &bull; Erases opened design data and AR reference rasters from memory.<br />
      &bull; Removes OPFS (<code>derived/</code>), <code>localStorage</code>, <code>sessionStorage</code>, and all Cache Storage entries.<br />
      &bull; Unregisters active Service Workers.</p>
      <p>On Windows and Linux desktop installations, the standalone launcher keeps a local Chromium profile folder (<code>%LOCALAPPDATA%\xprobe\profile</code> on Windows and <code>~/.local/share/xprobe/profile</code> on Linux). Usual reinstalls keep this folder. To remove it, use the Windows <strong>xprobe (Reset Profile)</strong> shortcut or the <code>--reset-profile</code> installer flag. On Linux, run <code>~/.local/share/xprobe/launch.sh --reset-profile</code>.</p>
      <p>On macOS, the standalone <code>WKWebView</code> app keeps data in <code>~/Library/WebKit/top.jackdojade.xprobe</code>, <code>~/Library/Caches/top.jackdojade.xprobe</code>, and <code>~/Library/HTTPStorages/top.jackdojade.xprobe</code>. Usual reinstalls keep these directories. To erase them, run <code>~/Applications/xprobe.app/Contents/Resources/reset-profile.sh</code> or give <code>--reset-profile</code> to the installer <code>run.sh</code>.</p>
      <p>When you open the web version on HTTPS, the hosting service or CDN can temporarily record standard connection data (for example, IP address and browser type) for safety and delivery. In hosted web and installed PWA sessions, automatic update checks are ON by default. These checks get <code>./version.json</code> and <code>./sw.js</code> on startup, tab focus, network reconnect, and at intervals of 15 minutes while you can see the tab. Each check sends standard HTTP connection metadata (for example, IP address and browser User-Agent) to the source host. You can set automatic update checks to OFF in <strong>Settings &rarr; Automatic update checks</strong>. You can always do a manual update check.</p>
      <h3>3. Cookies</h3>
      <p><strong><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> does not use cookies.</strong> <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> does not keep or read tracking, analytics, advertising, or session cookies.</p>
      <h3>4. Voluntary Support (buycoffee.to)</h3>
      <p>The optional <strong>buycoffee.to</strong> button opens an external website with its own terms and privacy policy. A contribution is voluntary. It does not give more functions, licenses, or support.</p>
      <h3>5. Engineering Verification and Warranty Disclaimer</h3>
      <p>Unless required by applicable law or agreed to in writing, software distributed under the Apache License, Version 2.0 is distributed on an &ldquo;AS IS&rdquo; BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied, including, without limitation, any warranties or conditions of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A PARTICULAR PURPOSE. You are solely responsible for determining the appropriateness of using or redistributing the software and assume any risks associated with your exercise of permissions under the License. Always compare schematic, netlist, BOM, PCB layout, 3D model, and Live AR data with your initial design source files before fabrication, assembly, or sign-off.</p>
      <h3>6. Intellectual Property and Third-Party Software</h3>
      <p><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> v__APP_VERSION__ &middot; Engineered by <strong>Viktar Hryhoryeu</strong> <em>(with Google Gemini)</em>. Copyright 2026 Viktar Hryhoryeu. Licensed with the <strong>Apache License, Version 2.0</strong>. Full offline license texts for <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> (Apache-2.0) and bundled third-party components are below. They include the full SIL Open Font License, Version 1.1 (OFL-1.1) for Roboto, Roboto Mono, and Space Grotesk. The distributed <code>LICENSE</code> and <code>THIRD_PARTY_LICENSES.txt</code> files also contain these texts.</p>
      <div class="gem-license-viewer" id="gem-offline-license-viewer">
        <details class="gem-license-details" id="gem-license-apache">
          <summary>Apache License, Version 2.0 &amp; Project Notices (Offline)</summary>
          <pre class="gem-license-pre">__OFFLINE_APACHE_LICENSE_TEXT__</pre>
        </details>
        <details class="gem-license-details" id="gem-license-third-party">
          <summary>Third-Party Licenses &amp; SIL OFL-1.1 Full Text (Offline)</summary>
          <pre class="gem-license-pre">__OFFLINE_THIRD_PARTY_LICENSES_TEXT__</pre>
        </details>
      </div>
      <p><strong>Optional online references:</strong> <a href="https://www.apache.org/licenses/LICENSE-2.0" target="_blank" rel="noopener noreferrer">Apache-2.0 (apache.org)</a> &middot; <a href="https://raw.githubusercontent.com/jackdojade/xprobe/refs/heads/main/LICENSE" target="_blank" rel="noopener noreferrer"><code>LICENSE</code> (GitHub)</a> &middot; <a href="https://github.com/jackdojade/xprobe" target="_blank" rel="noopener noreferrer">GitHub repository</a>.</p>
      <p><strong>Third-Party Components:</strong></p>
      <p>&bull; <strong>Mozilla PDF.js (v4.10.38)</strong> &mdash; Copyright Mozilla Foundation. Licensed under the Apache License, Version 2.0.<br />
      &bull; <strong>OpenCV.js (v4.10.0)</strong> &mdash; Copyright OpenCV team, Intel Corporation, and contributors (compiled with Emscripten, MIT/NCSA). Licensed under the Apache License, Version 2.0.<br />
      &bull; <strong>Roboto and Roboto Mono Fonts</strong> &mdash; Copyright 2011 The Roboto Project Authors; Copyright 2015 The Roboto Mono Project Authors. Licensed under the SIL Open Font License, Version 1.1 (OFL-1.1).<br />
      &bull; <strong>Space Grotesk Font</strong> &mdash; Copyright 2020 The Space Grotesk Project Authors; Copyright Florian Karsten. Licensed under the SIL Open Font License, Version 1.1 (OFL-1.1).<br />
      &bull; <strong>Google Material Icons and Material Symbols</strong> &mdash; Copyright Google LLC. Licensed under the Apache License, Version 2.0.<br />
      &bull; <strong>buycoffee.to Button Graphics</strong> &mdash; Trademarks and brand assets of buycoffee.to (Coffee Cup Sp. z o.o.). Used only to connect to the author&apos;s support page and not included in the Apache-2.0 license.</p>
      <p><strong>External Sources:</strong></p>
      <p><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> does not include source code, text, or images from the external sources that follow.</p>
      <p>&bull; <strong>arucogrid.com</strong> (Sebastian Bitsch, <a href="https://www.arucogrid.com/" target="_blank" rel="noopener noreferrer">https://www.arucogrid.com/</a>) &mdash; External source for ArUco and ChArUco target layouts, vector PDF print scale, and camera calibration theory. Copyright: Sebastian Bitsch (all rights reserved). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> makes all target layouts and PDF files independently with OpenCV.js.<br />
      &bull; <strong>ARDW (ubicomplab/ar-debug-workbench)</strong> (UbiComp Lab, University of Washington, UIST 2022, <a href="https://github.com/ubicomplab/ar-debug-workbench" target="_blank" rel="noopener noreferrer">https://github.com/ubicomplab/ar-debug-workbench</a>) &mdash; External source for the AR PCB workbench method. License: GNU General Public License, Version 3.0 (GPL-3.0). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> uses different client-side code and does not include GPL-3.0 code.<br />
      &bull; <strong>KiCad</strong> (KiCad Developers Team, <a href="https://www.kicad.org/" target="_blank" rel="noopener noreferrer">https://www.kicad.org/</a>) &mdash; External source for GUI layout and element ideas (schematic navigation and PCB appearance panels). License: GNU General Public License, Version 3.0 or later (GPL-3.0-or-later). <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> uses independent web UI code and does not include GPL-3.0 code or assets.</p>
      <h3>7. Contact and Privacy Rights</h3>
      <p>For questions, licensing, or privacy and GDPR requests, contact <a href="mailto:contact@jackdojade.top">contact@jackdojade.top</a>. You can also send a complaint to the Polish Data Protection Authority (UODO, Urz&#261;d Ochrony Danych Osobowych).</p>
    </div>
  </div>
</div>

<!-- Centered Search Overlay Modal -->
<div class="gem-search-backdrop" id="gem-search-modal" role="dialog" aria-modal="true" aria-label="Search items">
  <div class="gem-search-modal">
    <div class="gem-search-modal-head">
      <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z" />
      </svg>
      <input type="text" id="gem-search-input" placeholder="Search items" aria-label="Search items" role="combobox" aria-autocomplete="list" aria-controls="gem-search-results" aria-expanded="false" autocomplete="off" spellcheck="false" />
      <button type="button" class="gem-search-clear-btn" id="gem-search-clear" aria-label="Clear search">Clear</button>
      <button type="button" class="gem-search-close-btn" id="gem-search-close" aria-label="Close search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
          <line x1="18" y1="6" x2="6" y2="18" />
          <line x1="6" y1="6" x2="18" y2="18" />
        </svg>
      </button>
    </div>
    <div class="gem-search-section-lbl" id="gem-search-section-lbl" hidden></div>
    <div class="gem-search-no-results" id="gem-search-status" role="status" aria-live="polite"></div>
    <div class="gem-search-results" id="gem-search-results" role="listbox" aria-label="Search results" hidden></div>
  </div>
</div>

<!-- How to Use Modal -->
<div class="gem-modal-backdrop" id="gem-howto-modal" role="dialog" aria-modal="true" aria-labelledby="gem-howto-title">
  <div class="gem-modal gem-howto-modal">
    <div class="gem-modal-head">
      <h2 class="gem-modal-title" id="gem-howto-title">How to use</h2>
      <button type="button" class="gem-modal-x" id="gem-howto-x" aria-label="Close how to use">&times;</button>
    </div>
    <div class="howto-body">
      <div class="gem-seg howto-tabs" role="tablist" aria-label="How to use sections">
        <button type="button" class="gem-seg-btn active" id="howto-tab-0" role="tab" aria-selected="true" aria-controls="howto-panel-0" tabindex="0" data-howto-tab="0">Modes</button>
        <button type="button" class="gem-seg-btn" id="howto-tab-1" role="tab" aria-selected="false" aria-controls="howto-panel-1" tabindex="-1" data-howto-tab="1">File combinations</button>
        <button type="button" class="gem-seg-btn" id="howto-tab-2" role="tab" aria-selected="false" aria-controls="howto-panel-2" tabindex="-1" data-howto-tab="2">Hotkeys</button>
      </div>

      <div class="howto-panels">
        <!-- Tab 0: Modes -->
        <div class="howto-panel active" id="howto-panel-0" data-howto-panel="0" role="tabpanel" aria-labelledby="howto-tab-0">
          <p class="howto-intro"><span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> operates fully offline in local device memory. Select a mode from the sidebar or top bar to inspect your design.</p>
          <div class="howto-mode-list" id="howto-mode-track" role="region" aria-label="Modes gallery" tabindex="0">
            <div class="howto-mode-card">
              <div class="howto-mode-media" data-howto-demo="cross-probe">
                <img src="./howto/mode-cross-probe.webp" alt="Cross-probe" loading="lazy" decoding="async" />
              </div>
              <div class="howto-mode-copy">
                <div class="howto-mode-head">
                  <span class="howto-mode-title">Cross-probe</span>
                  <span class="howto-mode-tag">Dual pane</span>
                </div>
                <p>Shows two synchronized panes side by side (default: Schematic and PCB). You can set each pane to Schematic, PCB, 3D, or Live AR. Click an item in one pane to highlight it in the other pane. Drag the center divider to change pane width.</p>
              </div>
            </div>
            <div class="howto-mode-card">
              <div class="howto-mode-media" data-howto-demo="schematic">
                <img src="./howto/mode-schematic.webp" alt="Schematic" loading="lazy" decoding="async" />
              </div>
              <div class="howto-mode-copy">
                <div class="howto-mode-head">
                  <span class="howto-mode-title">Schematic</span>
                  <span class="howto-mode-tag">SCH</span>
                </div>
                <p>Shows schematic sheets from VisECAD (<code>*_SCH.ccz</code>) or PDF files. Includes the Properties panel, hierarchical sheet tree, and Selection filter (Symbols and Wires). Press <code>⇧&larr;</code>/<code>&rarr;</code> or <code>PgUp</code>/<code>PgDn</code> to change sheets.</p>
              </div>
            </div>
            <div class="howto-mode-card">
              <div class="howto-mode-media" data-howto-demo="pcb">
                <img src="./howto/mode-pcb.webp" alt="PCB layout" loading="lazy" decoding="async" />
              </div>
              <div class="howto-mode-copy">
                <div class="howto-mode-head">
                  <span class="howto-mode-title">PCB layout</span>
                  <span class="howto-mode-tag">PCB</span>
                </div>
                <p>Shows 2D copper, silkscreen, soldermask, and drill layers from VisECAD (<code>*_PCB.ccz</code>), ODB++, IPC-2581, GenCAD, or Gerber/Excellon files. It includes the Appearance panel (Layers, Objects, Nets, Props), layer presets, board flip (<code class="howto-single-key" data-single-key="V">V</code>), saved viewports, and Selection filter. Press <code>⇧&uarr;</code>/<code>&darr;</code> or <code>PgUp</code>/<code>PgDn</code> to step through layers. Press <code class="howto-single-key" data-single-key="H">H</code> to cycle not-active layer visibility (Normal, Dim, Hide).</p>
              </div>
            </div>
            <div class="howto-mode-card">
              <div class="howto-mode-media" data-howto-demo="3d">
                <img src="./howto/mode-3d.webp" alt="3D model" loading="lazy" decoding="async" />
              </div>
              <div class="howto-mode-copy">
                <div class="howto-mode-head">
                  <span class="howto-mode-title">3D model</span>
                  <span class="howto-mode-tag">3D</span>
                </div>
                <p>Shows an interactive WebGL2 3D board and optional 3D model (<code>.glb</code>, <code>.gltf</code>, <code>.step</code>, <code>.stpz</code>, <code>.u3d</code>, <code>3D .pdf</code>, <code>.wrl</code>, <code>.ply</code>, <code>.stl</code>, <code>.brep</code>, <code>.xao</code>, <code>.emn/.emp</code>). Includes the ViewCube, Isometric/Perspective switch, Orbit and Pan tools, X-Ray mode, and layer, part, and net inspection.</p>
              </div>
            </div>
            <div class="howto-mode-card">
              <div class="howto-mode-media" data-howto-demo="ar">
                <img src="./howto/mode-ar.webp" alt="Live AR view" loading="lazy" decoding="async" />
              </div>
              <div class="howto-mode-copy">
                <div class="howto-mode-head">
                  <span class="howto-mode-title">Live AR view</span>
                  <span class="howto-mode-tag">AR</span>
                </div>
                <p>This mode uses your device camera and offline OpenCV.js. It projects PCB footprints, pads, tracks, and nets onto a physical PCB on a printed ArUco grid. It includes ArUco and ChArUco Target Generators, camera lens calibration, and 2-corner, 4-corner, or PCB-contour alignment. It also cross-probes with Schematic, PCB, or 3D panes.</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Tab 1: File combinations -->
        <div class="howto-panel" id="howto-panel-1" data-howto-panel="1" role="tabpanel" aria-labelledby="howto-tab-1">
          <p class="howto-intro">Open <strong>Add files</strong> (<code>A</code>) and add files together or one after the other. <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> automatically detects the file set.</p>
          <table class="howto-table">
            <colgroup>
              <col class="howto-col-comb" />
              <col class="howto-col-modes" />
              <col class="howto-col-pros" />
              <col class="howto-col-cons" />
            </colgroup>
            <thead>
              <tr>
                <th>File combination</th>
                <th>Available modes</th>
                <th>Pros of adding</th>
                <th>Cons of omitting</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>VisECAD pair</strong><br /><code>*_SCH.ccz</code> + <code>*_PCB.ccz</code></td>
                <td>Cross-probe, SCH, PCB, 3D, AR</td>
                <td>Full native cross-probe, pin and net links, and sheet hierarchy with two files.</td>
                <td>Cannot cross-probe SCH and PCB if one file is missing.</td>
              </tr>
              <tr>
                <td><strong>VisECAD single</strong><br /><code>*_SCH.ccz</code> or <code>*_PCB.ccz</code></td>
                <td>SCH only, or PCB + 3D + AR</td>
                <td>Fast inspection of one view when the other file is not available.</td>
                <td>No cross-probe between schematic and PCB.</td>
              </tr>
              <tr>
                <td><strong>Generic full set</strong><br />SCH <code>.pdf</code> + PCB + BOM <code>.xlsx</code> + Netlist</td>
                <td>Cross-probe, SCH, PCB, 3D, AR</td>
                <td>Full cross-probe across standard CAD exports, BOM data, and accurate pin links.</td>
                <td>Four exported files from your CAD tool are necessary.</td>
              </tr>
              <tr>
                <td><strong>Generic SCH + PCB</strong><br />SCH <code>.pdf</code> + ODB++ / IPC-2581 / GenCAD / Gerber</td>
                <td>Cross-probe, SCH, PCB, 3D, AR</td>
                <td>Cross-probes RefDes and nets from PCB data with two files.</td>
                <td>No BOM MPN/value fields. Less accurate pin links on PDF schematics.</td>
              </tr>
              <tr>
                <td><strong>Generic SCH + Netlist</strong><br />SCH <code>.pdf</code> + <code>.edn</code>/<code>.net</code>/<code>.ipc</code></td>
                <td>SCH only</td>
                <td>Clickable components, pins, and net highlight on schematic PDFs without PCB data.</td>
                <td>No PCB, 3D, or Live AR views.</td>
              </tr>
              <tr>
                <td><strong>Generic SCH only</strong><br />SCH <code>.pdf</code></td>
                <td>SCH only (visual)</td>
                <td>Quick offline schematic PDF viewer with sheet navigation and zoom.</td>
                <td>No clickable components, nets, or cross-probing.</td>
              </tr>
              <tr>
                <td><strong>Generic PCB only</strong><br />ODB++, IPC-2581, GenCAD, or Gerber/Excellon</td>
                <td>PCB, 3D, AR</td>
                <td>Full 2D stackup, 3D board extrusion, and Live AR projection.</td>
                <td>No schematic view. Raw Gerber without X2 or IPC-D-356 has no nets or RefDes.</td>
              </tr>
              <tr>
                <td><strong>Optional: BOM</strong><br /><code>.xlsx</code> (added to any set)</td>
                <td>Enriches all modes</td>
                <td>Adds MPN, manufacturer, value, description, and DNP status to Properties and Search.</td>
                <td>Properties and Search show only CAD-embedded fields.</td>
              </tr>
              <tr>
                <td><strong>Optional: Netlist</strong><br />EDIF, KiCad, IPC-D-356, and other netlist formats</td>
                <td>Enriches SCH, PCB, Gerber, 3D</td>
                <td>Adds net names and pad links to Gerber and PDF schematics. Lets 3D XY mapping work without PCB (IPC-D-356).</td>
                <td>Raw Gerber has no net data. PDF schematics do not have pin-level links.</td>
              </tr>
              <tr>
                <td><strong>Optional: 3D model</strong><br /><code>.glb</code>, <code>.step</code>, <code>.stl</code>, <code>.wrl</code>, <code>.emn</code>, and other 3D formats</td>
                <td>3D (alone or cross-probed)</td>
                <td>Shows mechanical 3D parts. Formats like <code>.glb</code>, <code>.step</code>, and <code>.emn</code> keep RefDes names.</td>
                <td>3D mode shows only the extruded PCB substrate and copper layers.</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Tab 2: Hotkeys -->
        <div class="howto-panel" id="howto-panel-2" data-howto-panel="2" role="tabpanel" aria-labelledby="howto-tab-2">
          <p class="howto-intro" id="howto-hotkeys-intro">Pane-local single-key shortcuts operate on the focused pane. Change shortcut mode in Settings.</p>
          <table class="howto-table">
            <colgroup>
              <col class="howto-col-key" />
              <col class="howto-col-scope" />
              <col class="howto-col-act" />
            </colgroup>
            <thead>
              <tr>
                <th>Shortcut</th>
                <th>Scope</th>
                <th>Task</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="howto-kbd howto-mod-key" data-mod-key="F">Ctrl+F</span></td>
                <td>Global</td>
                <td>Open Search overlay (RefDes, MPN, value, net).</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="A">A</span></td>
                <td>Global</td>
                <td>Open Add files window.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="?">?</span> / <span class="howto-kbd">F1</span></td>
                <td>Global</td>
                <td>Open How to use window.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="1">1</span> &ndash; <span class="howto-kbd howto-single-key" data-single-key="5">5</span></td>
                <td>Global</td>
                <td>Switch view mode: <code>1</code> Cross-probe, <code>2</code> SCH, <code>3</code> PCB, <code>4</code> 3D, <code>5</code> Live AR.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">Esc</span></td>
                <td>Global</td>
                <td>Close active window or menu, cancel AR alignment, deactivate ruler, or erase selection.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-mod-key" data-mod-key="⇧M">Ctrl+⇧+M</span></td>
                <td>PCB / 3D / Live AR</td>
                <td>Activate or deactivate the ruler to measure distance between two points.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">⇧+Click</span></td>
                <td>All views / Search</td>
                <td>Add or remove items in multi-selection.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">Home</span></td>
                <td>Active pane</td>
                <td>Fit active view (page, board, 3D model, or AR).</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="+">+</span> / <span class="howto-kbd howto-single-key" data-single-key="-">-</span></td>
                <td>Focused pane</td>
                <td>Zoom in or zoom out the focused pane.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">⇧&larr;</span> / <span class="howto-kbd">⇧&rarr;</span> or <span class="howto-kbd">PgUp</span> / <span class="howto-kbd">PgDn</span></td>
                <td>Schematic</td>
                <td>Previous or next schematic sheet.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">⇧&uarr;</span> / <span class="howto-kbd">⇧&darr;</span> or <span class="howto-kbd">PgUp</span> / <span class="howto-kbd">PgDn</span></td>
                <td>PCB</td>
                <td>Previous or next PCB layer.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">&larr;</span> / <span class="howto-kbd">&rarr;</span> / <span class="howto-kbd">Home</span> / <span class="howto-kbd">End</span></td>
                <td>Tabs / How to use</td>
                <td>Switch focused Appearance tabs or How to use tabs.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd">&uarr;</span> / <span class="howto-kbd">&darr;</span></td>
                <td>Search</td>
                <td>Previous or next Search result.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="H">H</span></td>
                <td>PCB</td>
                <td>Cycle not-active layer display: Normal, Dim, Hide.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="V">V</span></td>
                <td>PCB</td>
                <td>Flip board view (top or bottom mirror).</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-mod-key" data-mod-key="1–7">Ctrl+1–7</span></td>
                <td>3D</td>
                <td>Standard 3D views: <code>1</code> Front, <code>2</code> Back, <code>3</code> Left, <code>4</code> Right, <code>5</code> Top, <code>6</code> Bottom, <code>7</code> Isometric.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="T">T</span> / <span class="howto-kbd howto-single-key" data-single-key="B">B</span></td>
                <td>3D</td>
                <td>Set 3D camera to Top or Bottom view.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="I">I</span> / <span class="howto-kbd howto-single-key" data-single-key="P">P</span></td>
                <td>3D</td>
                <td>Change between Isometric (Orthographic) and Perspective projection.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="O">O</span> / <span class="howto-kbd howto-single-key" data-single-key="H">H</span></td>
                <td>3D</td>
                <td>Activate 3D Orbit or Pan tool.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="F">F</span> / <span class="howto-kbd howto-single-key" data-single-key="Space">Space</span></td>
                <td>3D</td>
                <td><code>F</code> fits the 3D model. <code>Space</code> sets default Top view and fits.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="X">X</span></td>
                <td>3D</td>
                <td>Set 3D X-Ray mode ON or OFF.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="F">F</span> / <span class="howto-kbd howto-single-key" data-single-key="T">T</span></td>
                <td>Live AR</td>
                <td><code>F</code> starts or stops Live AR. <code>T</code> sets camera light ON or OFF.</td>
              </tr>
              <tr>
                <td><span class="howto-kbd howto-single-key" data-single-key="C">C</span> / <span class="howto-kbd howto-single-key" data-single-key="R">R</span> / <span class="howto-kbd">Enter</span></td>
                <td>Live AR</td>
                <td><code>C</code> captures a calibration frame. <code>R</code> erases alignment. <code>Enter</code> accepts the PCB contour.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- App Update Proposition Toast -->
<div class="gem-update-toast" id="gem-update-toast" role="status" aria-live="polite" hidden>
  <div class="gem-update-toast-title" id="gem-update-toast-title">New version available</div>
  <div class="gem-update-toast-sub" id="gem-update-toast-sub">A new version of <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> is available to install.</div>
  <div class="gem-update-toast-actions">
    <button type="button" class="gem-btn gem-btn-sm" id="gem-update-later-btn">Close</button>
    <button type="button" class="gem-btn gem-btn-primary gem-btn-sm" id="gem-update-install-btn">Install update</button>
  </div>
</div>

<!-- Persistent Screen Reader Live Regions -->
<div id="xprobe-live-polite" class="sr-only" role="status" aria-live="polite" aria-atomic="true"></div>
<div id="xprobe-live-assertive" class="sr-only" role="alert" aria-live="assertive" aria-atomic="true"></div>

__VIEWER_SCRIPTS__
</body>
</html>
"""

GEMINI_SHELL_JS = r"""
(function initGeminiShell() {
  const sidebar = document.getElementById('gem-sidebar');
  const sidebarBackdrop = document.getElementById('gem-sidebar-backdrop');
  const topbarMenuBtn = document.getElementById('gem-topbar-menu-btn');
  const topbarModeWrap = document.getElementById('gem-topbar-mode-wrap');
  const topbarModeBtn = document.getElementById('gem-topbar-mode-btn');
  const topbarModeLabel = document.getElementById('gem-topbar-mode-label');
  const topbarModePopup = document.getElementById('gem-topbar-mode-popup');
  const modeOptSplit = document.getElementById('gem-mode-opt-split');
  const modeOptSch = document.getElementById('gem-mode-opt-sch');
  const modeOptPcb = document.getElementById('gem-mode-opt-pcb');
  const modeOpt3d = document.getElementById('gem-mode-opt-3d');
  const modeOptAr = document.getElementById('gem-mode-opt-ar');
  const topbarSplitBadge = document.getElementById('gem-topbar-split-badge');
  const sidebarSplitBadge = document.getElementById('gem-sidebar-split-badge');
  const viewSplitTip = document.getElementById('gem-view-split-tip');
  const topbarMoreWrap = document.getElementById('gem-topbar-more-wrap');
  const topbarAddBtn = document.getElementById('gem-topbar-add-btn');
  const topbarMoreBtn = document.getElementById('gem-topbar-more-btn');
  const topbarMorePopup = document.getElementById('gem-topbar-more-popup');
  const moreHowtoBtn = document.getElementById('gem-more-howto-btn');
  const moreTermsBtn = document.getElementById('gem-more-terms-btn');
  const brandLink = document.getElementById('gem-brand-link');
  const collapseBtn = document.getElementById('gem-collapse-btn');
  const addFilesBtn = document.getElementById('gem-add-files-btn');
  const addFilesTip = document.getElementById('gem-add-files-tip');
  const addFilesModal = document.getElementById('gem-add-files-modal');
  const addFilesX = document.getElementById('gem-add-files-x');
  const howtoBtn = document.getElementById('gem-howto-btn');
  const howtoModal = document.getElementById('gem-howto-modal');
  const howtoX = document.getElementById('gem-howto-x');
  const searchBtn = document.getElementById('gem-search-btn');
  const searchBtnTop = document.getElementById('gem-search-btn-top');
  const searchTipTop = document.getElementById('gem-search-tip-top');
  const searchTipCollapsed = document.getElementById('gem-search-tip-collapsed');
  const searchModal = document.getElementById('gem-search-modal');
  const searchClose = document.getElementById('gem-search-close');
  const searchInput = document.getElementById('gem-search-input');
  const searchClear = document.getElementById('gem-search-clear');
  const searchSectionLbl = document.getElementById('gem-search-section-lbl');
  const searchStatus = document.getElementById('gem-search-status');
  const searchResults = document.getElementById('gem-search-results');
  const settingsBtn = document.getElementById('gem-settings-btn');
  const settingsModal = document.getElementById('gem-settings-modal');
  const settingsX = document.getElementById('gem-settings-x');
  const themeAutoBtn = document.getElementById('gem-theme-auto');
  const themeLightBtn = document.getElementById('gem-theme-light');
  const themeDarkBtn = document.getElementById('gem-theme-dark');
  const shortcutsStandardBtn = document.getElementById('gem-shortcuts-standard');
  const shortcutsAltShiftBtn = document.getElementById('gem-shortcuts-altshift');
  const shortcutsOffBtn = document.getElementById('gem-shortcuts-off');
  const dropzone = document.getElementById('gem-dropzone');
  const dropzoneIconUpload = document.getElementById('gem-dropzone-icon-upload');
  const dropzoneIconReady = document.getElementById('gem-dropzone-icon-ready');
  const dropzoneTitle = document.getElementById('gem-dropzone-title');
  const directFilesInput = document.getElementById('gem-files-input');
  const folderStatus = document.getElementById('gem-folder-status');
  const clearDataBtn = document.getElementById('gem-clear-data-btn');
  const clearDataStatus = document.getElementById('gem-clear-data-status');
  const installBtn = document.getElementById('gem-install-btn');
  const installCard = document.getElementById('gem-install-card');
  const modalInstallBtn = document.getElementById('gem-modal-install-btn');
  const installHint = document.getElementById('gem-install-hint');
  const updateCard = document.getElementById('gem-update-card');
  const modalUpdateTitle = document.getElementById('gem-modal-update-title');
  const modalUpdateSub = document.getElementById('gem-modal-update-sub');
  const modalUpdateBtn = document.getElementById('gem-modal-update-btn');
  const updatesGroup = document.getElementById('gem-updates-group');
  const autoUpdateSegEl = document.getElementById('gem-auto-update-seg');
  const autoUpdateOnBtn = document.getElementById('gem-auto-update-on');
  const autoUpdateOffBtn = document.getElementById('gem-auto-update-off');
  const checkUpdateBtn = document.getElementById('gem-check-update-btn');
  const updateCheckStatus = document.getElementById('gem-update-check-status');
  const updateToast = document.getElementById('gem-update-toast');
  const updateToastTitle = document.getElementById('gem-update-toast-title');
  const updateToastSub = document.getElementById('gem-update-toast-sub');
  const updateInstallBtn = document.getElementById('gem-update-install-btn');
  const updateLaterBtn = document.getElementById('gem-update-later-btn');

  // ── PWA SERVICE WORKER, UPDATES & ONE-CLICK INSTALL ────────────────
  const isInstalledQuery = new URLSearchParams(location.search).get('installed') === '1';
  let deferredInstallPrompt = null;
  let isRelatedAppInstalled = false;

  function isStandaloneDisplayMode() {
    if (
      window.__SCH_PCB_DESKTOP_APP__ === true ||
      isInstalledQuery ||
      window.navigator.standalone === true
    ) {
      return true;
    }
    if (!window.matchMedia) return false;
    return (
      window.matchMedia('(display-mode: standalone)').matches ||
      window.matchMedia('(display-mode: minimal-ui)').matches ||
      window.matchMedia('(display-mode: window-controls-overlay)').matches ||
      window.matchMedia('(display-mode: fullscreen)').matches
    );
  }

  const isHostedPwa =
    window.__STANDALONE_PWA__ === true &&
    window.__SCH_PCB_DESKTOP_APP__ !== true &&
    location.hostname !== 'appassets.androidplatform.net' &&
    location.hostname !== 'appassets.localhost' &&
    (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1');

  function setInstallUiHidden(hide) {
    if (installBtn) installBtn.hidden = !!hide;
    if (installCard) installCard.hidden = !!hide;
  }

  function syncInstallUiState() {
    const hide = !window.__STANDALONE_PWA__ || isStandaloneDisplayMode() || isRelatedAppInstalled;
    setInstallUiHidden(hide);
    if (hide) {
      deferredInstallPrompt = null;
    }
    return hide;
  }

  syncInstallUiState();

  const AUTO_UPDATE_KEY = 'sch_odb_viewer_auto_update_v1';

  function readAutoUpdateEnabled() {
    try {
      return localStorage.getItem(AUTO_UPDATE_KEY) !== 'off';
    } catch (_) {
      return true;
    }
  }

  let autoUpdateChecksEnabled = readAutoUpdateEnabled();

  function syncAutoUpdateUi() {
    if (updatesGroup) updatesGroup.hidden = !isHostedPwa;
    if (autoUpdateOnBtn) {
      autoUpdateOnBtn.classList.toggle('active', autoUpdateChecksEnabled);
      autoUpdateOnBtn.setAttribute('aria-pressed', String(autoUpdateChecksEnabled));
    }
    if (autoUpdateOffBtn) {
      autoUpdateOffBtn.classList.toggle('active', !autoUpdateChecksEnabled);
      autoUpdateOffBtn.setAttribute('aria-pressed', String(!autoUpdateChecksEnabled));
    }
    syncSegGroupRovingTabindex(autoUpdateSegEl);
  }

  function applyAutoUpdateChecks(enabled, opts = {}) {
    autoUpdateChecksEnabled = enabled !== false;
    syncAutoUpdateUi();
    if (!opts.skipPersist) {
      try {
        localStorage.setItem(AUTO_UPDATE_KEY, autoUpdateChecksEnabled ? 'on' : 'off');
      } catch (_) {}
    }
  }

  syncAutoUpdateUi();

  const currentAppVersion = String(window.__APP_VERSION__ || '').trim();
  const currentAppBuild = String(window.__APP_BUILD__ || '').trim();
  let swRegistration = null;
  let waitingWorker = null;
  let detectedRemoteVersion = null;
  let dismissedVersionKey = '';
  let isApplyingUpdate = false;
  let pendingReloadOnControllerChange = false;
  let lastUpdateCheckAt = 0;
  let checkInFlight = null;

  function compareVersions(a, b) {
    const pa = String(a || '').replace(/^v/i, '').split('.').map((n) => parseInt(n, 10) || 0);
    const pb = String(b || '').replace(/^v/i, '').split('.').map((n) => parseInt(n, 10) || 0);
    const len = Math.max(pa.length, pb.length, 3);
    for (let i = 0; i < len; i++) {
      const da = pa[i] || 0;
      const db = pb[i] || 0;
      if (da > db) return 1;
      if (da < db) return -1;
    }
    return 0;
  }

  function isRemoteNewer(info) {
    if (!info || typeof info !== 'object') return false;
    if (info.version && currentAppVersion) {
      const cmp = compareVersions(info.version, currentAppVersion);
      if (cmp > 0) return true;
      if (cmp < 0) return false;
    }
    if (info.build && currentAppBuild && info.build !== currentAppBuild) {
      return true;
    }
    return false;
  }

  function getUpdateKey() {
    if (detectedRemoteVersion) {
      return `${detectedRemoteVersion.version || ''}:${detectedRemoteVersion.build || ''}`;
    }
    return waitingWorker ? 'sw-waiting' : '';
  }

  function presentUpdateProposition() {
    const hasRemote = isRemoteNewer(detectedRemoteVersion);
    const hasUpdate = !!waitingWorker || hasRemote;
    if (!hasUpdate) {
      if (updateCard) updateCard.hidden = true;
      if (updateToast) updateToast.hidden = true;
      if (settingsBtn) settingsBtn.classList.remove('has-update');
      return;
    }

    const nextVer = hasRemote ? detectedRemoteVersion.version : '';
    const hasDistinctVer = !!(nextVer && currentAppVersion && nextVer !== currentAppVersion);
    const titleText = hasDistinctVer ? `Update Available: v${nextVer}` : 'New Version Available';
    const xprobeWordmarkHtml = '<span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span>';
    const escVer = (v) => String(v ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
    const subHtml = hasDistinctVer
      ? `${xprobeWordmarkHtml} v${escVer(nextVer)} is ready to install (currently v${escVer(currentAppVersion)}). Installing reloads ${xprobeWordmarkHtml}.`
      : `A newer version of ${xprobeWordmarkHtml} is ready to install${currentAppVersion ? ` (currently v${escVer(currentAppVersion)})` : ''}. Installing reloads ${xprobeWordmarkHtml}.`;
    const btnText = isApplyingUpdate
      ? 'Installing…'
      : (hasDistinctVer ? `Install v${nextVer}` : 'Install Latest');

    if (modalUpdateTitle) modalUpdateTitle.textContent = titleText;
    if (modalUpdateSub) modalUpdateSub.innerHTML = subHtml;
    if (modalUpdateBtn) {
      modalUpdateBtn.textContent = btnText;
      modalUpdateBtn.disabled = isApplyingUpdate;
    }
    if (updateCard) updateCard.hidden = false;

    if (updateToastTitle) updateToastTitle.textContent = titleText;
    if (updateToastSub) updateToastSub.innerHTML = subHtml;
    if (updateInstallBtn) {
      updateInstallBtn.textContent = btnText;
      updateInstallBtn.disabled = isApplyingUpdate;
    }
    if (updateLaterBtn) updateLaterBtn.disabled = isApplyingUpdate;
    if (settingsBtn) settingsBtn.classList.add('has-update');

    const key = getUpdateKey();
    if (updateToast) {
      updateToast.hidden = !!(dismissedVersionKey && dismissedVersionKey === key);
    }
  }

  async function fetchRemoteVersion() {
    try {
      const resp = await fetch(`./version.json?ts=${Date.now()}`, { cache: 'no-store' });
      if (!resp || !resp.ok) return null;
      const data = await resp.json();
      if (!data || typeof data.version !== 'string') return null;
      return {
        version: data.version.trim(),
        build: typeof data.build === 'string' ? data.build.trim() : '',
      };
    } catch (_) {
      return null;
    }
  }

  function trackInstallingWorker(worker) {
    if (!worker) return;
    worker.addEventListener('statechange', () => {
      if (worker.state === 'installed' && navigator.serviceWorker.controller) {
        waitingWorker = worker;
        presentUpdateProposition();
      }
    });
  }

  function attachServiceWorkerRegistration(reg) {
    if (!reg) return;
    const isNewReg = swRegistration !== reg;
    swRegistration = reg;
    if (reg.waiting) {
      waitingWorker = reg.waiting;
      presentUpdateProposition();
    }
    if (reg.installing) {
      trackInstallingWorker(reg.installing);
    }
    if (isNewReg && typeof reg.addEventListener === 'function') {
      reg.addEventListener('updatefound', () => {
        if (reg.installing) trackInstallingWorker(reg.installing);
      });
    }
  }

  async function ensureServiceWorkerRegistered() {
    if (!isHostedPwa || !('serviceWorker' in navigator)) return null;
    if (swRegistration) return swRegistration;
    try {
      const reg = await navigator.serviceWorker.register('./sw.js', { scope: './', updateViaCache: 'none' });
      attachServiceWorkerRegistration(reg);
      return reg;
    } catch (_) {
      return null;
    }
  }

  async function checkForAppUpdate(opts = {}) {
    if (!isHostedPwa) return false;
    const manual = !!opts.manual;
    if (!manual && !autoUpdateChecksEnabled) return false;
    const now = Date.now();
    if (!manual && (now - lastUpdateCheckAt) < 30000) return false;
    if (checkInFlight) return checkInFlight;

    lastUpdateCheckAt = now;
    if (manual) {
      dismissedVersionKey = '';
      if (checkUpdateBtn) {
        checkUpdateBtn.disabled = true;
        checkUpdateBtn.textContent = 'Update check…';
      }
      if (updateCheckStatus) updateCheckStatus.textContent = 'Update check in progress…';
    }
    checkInFlight = (async () => {
      try {
        if (manual && !swRegistration && 'serviceWorker' in navigator) {
          await ensureServiceWorkerRegistered();
        }
        const [remoteInfo] = await Promise.all([
          fetchRemoteVersion(),
          swRegistration ? swRegistration.update().catch(() => null) : Promise.resolve(null),
        ]);
        if (swRegistration?.waiting) {
          waitingWorker = swRegistration.waiting;
        }
        if (swRegistration?.installing) {
          trackInstallingWorker(swRegistration.installing);
        }
        if (remoteInfo && isRemoteNewer(remoteInfo)) {
          detectedRemoteVersion = remoteInfo;
        }
        const found = !!waitingWorker || isRemoteNewer(detectedRemoteVersion);
        presentUpdateProposition();
        if (manual && updateCheckStatus) {
          if (found) {
            updateCheckStatus.textContent = 'Update available. Install it above.';
          } else if (remoteInfo) {
            updateCheckStatus.textContent = currentAppVersion
              ? `Up to date (v${currentAppVersion}).`
              : 'Up to date.';
          } else {
            updateCheckStatus.textContent = 'Cannot connect to the update server. Make sure that your connection works, and try again.';
          }
        }
        return found;
      } finally {
        if (manual && checkUpdateBtn) {
          checkUpdateBtn.disabled = false;
          checkUpdateBtn.textContent = 'Check now';
        }
        checkInFlight = null;
      }
    })();
    return checkInFlight;
  }

  function waitForWorkerInstalled(worker, timeoutMs = 10000) {
    return new Promise((resolve) => {
      if (!worker) return resolve(null);
      if (worker.state === 'installed' || worker.state === 'activated') return resolve(worker);
      if (worker.state === 'redundant') return resolve(null);
      const timer = setTimeout(() => resolve(swRegistration?.waiting || null), timeoutMs);
      worker.addEventListener('statechange', () => {
        if (worker.state === 'installed' || worker.state === 'activated') {
          clearTimeout(timer);
          resolve(worker);
        } else if (worker.state === 'redundant') {
          clearTimeout(timer);
          resolve(null);
        }
      });
    });
  }

  async function applyAppUpdate() {
    if (isApplyingUpdate || !isHostedPwa) return;
    isApplyingUpdate = true;
    presentUpdateProposition();

    try {
      if (swRegistration) {
        await swRegistration.update().catch(() => {});
        if (!waitingWorker && swRegistration.waiting) {
          waitingWorker = swRegistration.waiting;
        }
        if (!waitingWorker && swRegistration.installing) {
          const installed = await waitForWorkerInstalled(swRegistration.installing);
          if (installed && swRegistration.waiting) {
            waitingWorker = swRegistration.waiting;
          }
        }
      }

      if (waitingWorker) {
        pendingReloadOnControllerChange = true;
        waitingWorker.postMessage({ type: 'SKIP_WAITING' });
        setTimeout(() => {
          if (pendingReloadOnControllerChange) {
            pendingReloadOnControllerChange = false;
            location.reload();
          }
        }, 2500);
        return;
      }

      const probe = await fetch(`./index.html?ts=${Date.now()}`, { cache: 'no-store' }).catch(() => null);
      if (probe && probe.ok) {
        if ('caches' in window) {
          const keys = await caches.keys().catch(() => []);
          await Promise.all(
            keys
              .filter((k) => k.startsWith('xprobe-') || k.startsWith('sch-pcb-viewer-'))
              .map((k) => caches.delete(k).catch(() => false))
          );
        }
        if (swRegistration) {
          await swRegistration.unregister().catch(() => {});
        }
        location.reload();
        return;
      }

      const errMsg = 'Cannot reach server to install update. Check your connection and try again.';
      if (modalUpdateSub) modalUpdateSub.textContent = errMsg;
      if (updateToastSub) updateToastSub.textContent = errMsg;
      isApplyingUpdate = false;
      if (modalUpdateBtn) {
        modalUpdateBtn.disabled = false;
        modalUpdateBtn.textContent = 'Retry';
      }
      if (updateInstallBtn) {
        updateInstallBtn.disabled = false;
        updateInstallBtn.textContent = 'Retry';
      }
      if (updateLaterBtn) updateLaterBtn.disabled = false;
      return;
    } catch (_) {
      isApplyingUpdate = false;
      presentUpdateProposition();
    }
  }

  if (isHostedPwa) {
    if (modalUpdateBtn) modalUpdateBtn.addEventListener('click', applyAppUpdate);
    if (updateInstallBtn) updateInstallBtn.addEventListener('click', applyAppUpdate);
    if (updateLaterBtn) {
      updateLaterBtn.addEventListener('click', () => {
        dismissedVersionKey = getUpdateKey() || 'dismissed';
        if (updateToast) updateToast.hidden = true;
      });
    }
    if (autoUpdateOnBtn) {
      autoUpdateOnBtn.addEventListener('click', () => {
        applyAutoUpdateChecks(true);
        if (updateCheckStatus) updateCheckStatus.textContent = '';
        if (!swRegistration) ensureServiceWorkerRegistered();
      });
    }
    if (autoUpdateOffBtn) {
      autoUpdateOffBtn.addEventListener('click', () => {
        applyAutoUpdateChecks(false);
        if (updateCheckStatus) updateCheckStatus.textContent = '';
      });
    }
    initAccessibleSegGroup(autoUpdateSegEl);
    if (checkUpdateBtn) {
      checkUpdateBtn.addEventListener('click', () => {
        checkForAppUpdate({ manual: true });
      });
    }

    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('controllerchange', () => {
        if (pendingReloadOnControllerChange) {
          pendingReloadOnControllerChange = false;
          location.reload();
        }
      });
      if (autoUpdateChecksEnabled) {
        ensureServiceWorkerRegistered().then(() => {
          checkForAppUpdate();
        });
      } else if (typeof navigator.serviceWorker.getRegistration === 'function') {
        navigator.serviceWorker
          .getRegistration('./')
          .then((reg) => {
            if (reg) attachServiceWorkerRegistration(reg);
          })
          .catch(() => {});
      }
    } else if (autoUpdateChecksEnabled) {
      checkForAppUpdate();
    }

    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible' && autoUpdateChecksEnabled) checkForAppUpdate();
    });
    window.addEventListener('online', () => {
      if (autoUpdateChecksEnabled) checkForAppUpdate();
    });
    setInterval(() => {
      if (document.visibilityState === 'visible' && autoUpdateChecksEnabled) checkForAppUpdate();
    }, 15 * 60 * 1000);
  }

  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    if (syncInstallUiState()) return;
    deferredInstallPrompt = e;
    setInstallUiHidden(false);
    if (installHint) {
      installHint.innerHTML = 'Click Install app to add <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span> to your desktop for offline use.';
    }
  });
  window.addEventListener('appinstalled', () => {
    deferredInstallPrompt = null;
    isRelatedAppInstalled = true;
    syncInstallUiState();
  });

  if (window.matchMedia) {
    const displayQueries = [
      '(display-mode: standalone)',
      '(display-mode: minimal-ui)',
      '(display-mode: window-controls-overlay)',
      '(display-mode: fullscreen)',
      '(display-mode: browser)',
    ];
    for (const q of displayQueries) {
      try {
        const mql = window.matchMedia(q);
        const onDisplayChange = () => syncInstallUiState();
        if (typeof mql.addEventListener === 'function') {
          mql.addEventListener('change', onDisplayChange);
        } else if (typeof mql.addListener === 'function') {
          mql.addListener(onDisplayChange);
        }
      } catch (_) {}
    }
  }
  window.addEventListener('focus', syncInstallUiState);
  window.addEventListener('pageshow', syncInstallUiState);
  window.addEventListener('resize', syncInstallUiState);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      syncInstallUiState();
    }
  });

  if (isHostedPwa && navigator.getInstalledRelatedApps) {
    navigator.getInstalledRelatedApps()
      .then((apps) => {
        if (Array.isArray(apps) && apps.length > 0) {
          isRelatedAppInstalled = true;
          syncInstallUiState();
        }
      })
      .catch(() => {});
  }

  async function triggerOneClickInstall() {
    if (syncInstallUiState()) return;
    if (deferredInstallPrompt) {
      deferredInstallPrompt.prompt();
      try {
        const choice = await deferredInstallPrompt.userChoice;
        if (choice && choice.outcome === 'accepted') {
          deferredInstallPrompt = null;
          isRelatedAppInstalled = true;
          syncInstallUiState();
        }
      } catch (_) {}
      return;
    }
    openSettings();
    if (!installHint) return;
    if (location.protocol === 'file:') {
      installHint.innerHTML = 'To install onto your desktop with an app icon (no console window), double-click <code>Install xprobe.app</code> (macOS), <code>Install_xprobe.vbs</code> (Windows), or <code>Install_xprobe.sh</code> (Linux).';
    } else if (/iphone|ipad|ipod/i.test(navigator.userAgent) || (/macintosh/i.test(navigator.userAgent) && navigator.maxTouchPoints > 1)) {
      installHint.innerHTML = 'On iPhone / iPad, tap <strong>Share (↑) → Add to Home Screen</strong> to install as an offline app.';
    } else if (/android/i.test(navigator.userAgent)) {
      installHint.innerHTML = 'On Android, tap browser <strong>Menu (⋮) → Install app</strong> or <strong>Add to Home screen</strong>.';
    } else if (/safari/i.test(navigator.userAgent) && !/chrome|chromium|edg/i.test(navigator.userAgent)) {
      installHint.innerHTML = 'In Safari, click <strong>File → Add to Dock…</strong> to install as a standalone app.';
    } else {
      installHint.innerHTML = 'Click the <strong>Install</strong> icon in the Chrome / Edge address bar (top-right) or browser menu → <strong>Install <span class="xprobe-wordmark"><span class="xprobe-x">x</span><span class="xprobe-probe">probe</span></span></strong>.';
    }
  }

  if (installBtn) installBtn.addEventListener('click', () => { collapseIfCompact(); triggerOneClickInstall(); });
  if (modalInstallBtn) modalInstallBtn.addEventListener('click', triggerOneClickInstall);

  const THEME_KEY = 'sch_odb_viewer_theme_v1';
  const SHORTCUT_MODE_KEY = window.__XPROBE_SHORTCUTS__?.STORAGE_KEY || 'sch_odb_viewer_shortcut_mode_v1';

  const esc = (s) => String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

  function triggerResize() {
    requestAnimationFrame(() => window.__CP_API__?.resizeAndRender());
    setTimeout(() => window.__CP_API__?.resizeAndRender(), 230);
  }

  const viewSplitBtn = document.getElementById('gem-view-split');
  const viewSchBtn = document.getElementById('gem-view-sch');
  const viewPcbBtn = document.getElementById('gem-view-pcb');
  const view3dBtn = document.getElementById('gem-view-3d');
  const viewArBtn = document.getElementById('gem-view-ar');
  const cpSplitEl = document.getElementById('cp-split');
  const cpLeftPane = document.getElementById('cp-pane-left');
  const cpRightPane = document.getElementById('cp-pane-right');
  const cpViewPool = document.getElementById('cp-view-pool');
  const cpViews = {
    sch: document.getElementById('cp-view-sch'),
    pcb: document.getElementById('cp-view-pcb'),
    '3d': document.getElementById('cp-view-3d'),
    ar: document.getElementById('cp-view-ar'),
  };

  // Platform-aware Search & Add new files tooltips
  function isTouchMobilePlatform() {
    const ua = navigator.userAgent || '';
    const plat = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '';
    const isIos = /iphone|ipad|ipod/i.test(ua) || (/mac/i.test(plat) && navigator.maxTouchPoints > 1);
    const isAndroid = /android/i.test(ua);
    return isIos || isAndroid;
  }
  function getSearchTooltipText() {
    if (isTouchMobilePlatform()) return 'Search items';
    const ua = navigator.userAgent || '';
    const plat = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '';
    const isMac = /mac/i.test(plat) || /macintosh|mac os x/i.test(ua);
    return isMac ? 'Search items (⌘F)' : 'Search items (Ctrl+F)';
  }
  const searchTipText = getSearchTooltipText();
  if (searchTipTop) searchTipTop.textContent = searchTipText;
  if (searchTipCollapsed) searchTipCollapsed.textContent = searchTipText;
  if (searchBtnTop) searchBtnTop.setAttribute('aria-label', searchTipText);
  if (searchBtn) searchBtn.setAttribute('aria-label', searchTipText);
  const addFilesTipText = isTouchMobilePlatform() ? 'Add files' : 'Add files (A)';
  if (addFilesTip) addFilesTip.textContent = addFilesTipText;
  if (addFilesBtn) addFilesBtn.setAttribute('aria-label', addFilesTipText);
  if (topbarAddBtn) topbarAddBtn.setAttribute('title', addFilesTipText);

  const compactMql = window.matchMedia ? window.matchMedia('(max-width: 960px), (max-height: 500px)') : null;
  function isCompactViewport() {
    return compactMql ? compactMql.matches : (window.innerWidth <= 960 || window.innerHeight <= 500);
  }
  function collapseIfCompact() {
    if (isCompactViewport() && sidebar.classList.contains('expanded')) {
      setExpanded(false);
    }
  }
  function closeTopbarPopups() {
    if (topbarModePopup) topbarModePopup.classList.remove('open');
    if (topbarModeBtn) topbarModeBtn.setAttribute('aria-expanded', 'false');
    if (topbarMorePopup) topbarMorePopup.classList.remove('open');
    if (topbarMoreBtn) topbarMoreBtn.setAttribute('aria-expanded', 'false');
  }

  function setExpanded(expand) {
    const isExp = !!expand;
    const compact = isCompactViewport();
    if (isExp) closeTopbarPopups();
    sidebar.classList.toggle('expanded', isExp);
    if (sidebarBackdrop) {
      sidebarBackdrop.classList.toggle('open', isExp && compact);
    }
    if (topbarMenuBtn) {
      topbarMenuBtn.setAttribute('aria-expanded', isExp ? 'true' : 'false');
    }
    if (brandLink) {
      brandLink.setAttribute('aria-expanded', isExp ? 'true' : 'false');
      brandLink.removeAttribute('href');
      brandLink.removeAttribute('target');
      brandLink.removeAttribute('rel');
      if (isExp) {
        brandLink.removeAttribute('role');
        brandLink.removeAttribute('tabindex');
        brandLink.setAttribute('aria-label', 'xprobe');
      } else {
        brandLink.setAttribute('role', 'button');
        brandLink.setAttribute('tabindex', '0');
        brandLink.setAttribute('aria-label', 'Open sidebar');
      }
      if (document.activeElement === brandLink) brandLink.blur();
    }
    if (!isExp && document.activeElement === collapseBtn) collapseBtn.blur();
    if (!compact) triggerResize();
  }

  if (compactMql) {
    const onCompactChange = () => {
      closeTopbarPopups();
      if (isCompactViewport() && sidebar.classList.contains('expanded')) {
        setExpanded(false);
      } else if (sidebarBackdrop) {
        sidebarBackdrop.classList.toggle('open', isCompactViewport() && sidebar.classList.contains('expanded'));
      }
      triggerResize();
    };
    if (typeof compactMql.addEventListener === 'function') compactMql.addEventListener('change', onCompactChange);
    else if (typeof compactMql.addListener === 'function') compactMql.addListener(onCompactChange);
  }

  // ── VIEW MODE (SPLIT / SCH / PCB / 3D / AR) & FLEXIBLE SPLIT PANES ──
  const SHORT_MODE = { sch: 'SCH', pcb: 'PCB', '3d': '3D', ar: 'AR' };
  const FULL_MODE = {
    split: 'Cross-probe',
    sch: 'Schematic',
    pcb: 'PCB layout',
    '3d': '3D model',
    ar: 'Live AR view',
  };
  const CHECK_ICON_SVG = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" /></svg>';

  let currentViewMode = 'split';
  let splitMainMode = 'sch';      // left or top segment ('sch' | 'pcb' | '3d')
  let splitSecondaryMode = 'pcb'; // right or bottom segment ('sch' | 'pcb' | '3d' | 'ar')
  let lastCaps = { hasSch: true, hasPcb: true, has3d: false };
  let lastSplitDir = '';

  function closePaneModePopups() {
    document.querySelectorAll('.cp-pane-mode-popup.open').forEach((p) => p.classList.remove('open'));
    document.querySelectorAll('.cp-pane-mode-btn[aria-expanded="true"]').forEach((b) => b.setAttribute('aria-expanded', 'false'));
  }

  function updateSplitBadges() {
    const loadedCount = (lastCaps.hasSch ? 1 : 0) + (lastCaps.hasPcb ? 1 : 0) + (lastCaps.has3d ? 1 : 0);
    const label = loadedCount >= 2
      ? `${SHORT_MODE[splitMainMode] || 'SCH'} • ${SHORT_MODE[splitSecondaryMode] || 'PCB'}`
      : 'INOP';
    if (sidebarSplitBadge) sidebarSplitBadge.textContent = label;
    if (topbarSplitBadge) topbarSplitBadge.textContent = label;
    if (viewSplitTip) viewSplitTip.textContent = `Cross-probe (${label})`;
    if (viewSplitBtn) {
      viewSplitBtn.setAttribute(
        'aria-label',
        loadedCount >= 2
          ? `Cross-probe ${label}`
          : `Cross-probe ${label}, load at least two file types (Schematic, PCB, or 3D) to enable`,
      );
    }
  }

  function mountViewsForState() {
    if (!cpLeftPane || !cpRightPane || !cpViewPool) return;
    const mainKey = currentViewMode === 'split' ? splitMainMode : currentViewMode;
    const secKey = currentViewMode === 'split' ? splitSecondaryMode : null;
    Object.entries(cpViews).forEach(([key, el]) => {
      if (!el) return;
      if (key === mainKey) {
        if (el.parentElement !== cpLeftPane) cpLeftPane.appendChild(el);
      } else if (secKey && key === secKey) {
        if (el.parentElement !== cpRightPane) cpRightPane.appendChild(el);
      } else {
        if (el.parentElement !== cpViewPool) cpViewPool.appendChild(el);
      }
    });
    updateSplitBadges();
    window.__CP_API__?.syncPanelIcons?.();
    const arMounted = mainKey === 'ar' || secKey === 'ar';
    window.__CP_API__?.onArMountedChange?.(arMounted);
    const v3dMounted = mainKey === '3d' || secKey === '3d';
    if (v3dMounted) window.__CP_API__?.on3dMounted?.();
  }

  function renderPaneModePopup(wrap) {
    const popup = wrap.querySelector('.cp-pane-mode-popup');
    const viewEl = wrap.closest('.cp-view');
    if (!popup || !viewEl) return;
    const isMain = viewEl.parentElement === cpLeftPane;
    const currentKey = isMain ? splitMainMode : splitSecondaryMode;
    const options = ['sch', 'pcb', '3d', 'ar'];

    popup.innerHTML = '';
    options.forEach((key) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'cp-pane-mode-opt' + (key === currentKey ? ' selected' : '');
      btn.setAttribute('role', 'menuitemradio');
      btn.setAttribute('aria-checked', key === currentKey ? 'true' : 'false');

      let disabled = false;
      if (key === 'sch' && !lastCaps.hasSch) disabled = true;
      if (key === 'pcb' && !lastCaps.hasPcb) disabled = true;
      if (key === '3d' && !lastCaps.has3d) disabled = true;
      if (!isMain && splitMainMode === key) disabled = true;
      btn.disabled = disabled;

      btn.innerHTML = `<span class="cp-pane-mode-check" aria-hidden="true">${CHECK_ICON_SVG}</span><span>${FULL_MODE[key]}</span>`;
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (btn.disabled) return;
        if (isMain) {
          if (key !== splitMainMode) {
            const prevMain = splitMainMode;
            splitMainMode = key;
            if (splitSecondaryMode === key) {
              const otherAvailable =
                (prevMain === 'sch' && lastCaps.hasSch) ||
                (prevMain === 'pcb' && lastCaps.hasPcb) ||
                (prevMain === '3d' && lastCaps.has3d) ||
                prevMain === 'ar';
              splitSecondaryMode = otherAvailable ? prevMain : (lastCaps.hasPcb && key !== 'pcb' ? 'pcb' : lastCaps.hasSch && key !== 'sch' ? 'sch' : '3d');
            }
          }
        } else {
          splitSecondaryMode = key;
        }
        closePaneModePopups();
        mountViewsForState();
        triggerResize();
        if (key === '3d') window.__CP_API__?.resize3d?.();
      });
      popup.appendChild(btn);
    });
  }

  document.querySelectorAll('.cp-pane-mode-wrap').forEach((wrap) => {
    const btn = wrap.querySelector('.cp-pane-mode-btn');
    const popup = wrap.querySelector('.cp-pane-mode-popup');
    if (!btn || !popup) return;
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = !popup.classList.contains('open');
      closeTopbarPopups();
      closePaneModePopups();
      if (willOpen) {
        renderPaneModePopup(wrap);
        popup.classList.add('open');
        btn.setAttribute('aria-expanded', 'true');
      }
    });
  });

  function computeSplitDirection() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const isMobileOrTablet =
      (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) ||
      Math.min(w, h) <= 900;
    if (isMobileOrTablet) {
      // Mobile & tablet: horizontal (landscape) viewport -> vertical split; vertical (portrait) viewport -> horizontal split
      return w > h ? 'vertical' : 'horizontal';
    }
    // Desktop: maximized/wide viewport -> vertical split; narrow viewport -> horizontal split
    return (w >= 1024 && w >= h) ? 'vertical' : 'horizontal';
  }

  function applySplitOrientation(forceResize = false) {
    if (!cpSplitEl) return;
    const dir = computeSplitDirection();
    if (dir !== lastSplitDir) {
      lastSplitDir = dir;
      cpSplitEl.setAttribute('data-split-dir', dir);
      if (cpLeftPane && currentViewMode === 'split') {
        cpLeftPane.classList.add('resizing');
        cpLeftPane.style.flex = '0 0 50%';
        void cpLeftPane.offsetWidth;
        cpLeftPane.classList.remove('resizing');
      }
      window.__CP_API__?.syncMainSplitter?.(dir, 50);
      if (forceResize) triggerResize();
    }
  }

  function fitForViewMode(mode) {
    if (!window.__CP_API__) return;
    const runFit = () => {
      if (mode === 'sch') window.__CP_API__.fitSch?.();
      else if (mode === 'pcb') window.__CP_API__.fitPcb?.();
      else if (mode === '3d') window.__CP_API__.fit3d?.();
      else if (mode === 'split') {
        if (splitMainMode === 'sch' || splitSecondaryMode === 'sch') window.__CP_API__.fitSch?.();
        if (splitMainMode === 'pcb' || splitSecondaryMode === 'pcb') window.__CP_API__.fitPcb?.();
        if (splitMainMode === '3d' || splitSecondaryMode === '3d') window.__CP_API__.fit3d?.();
      }
    };
    requestAnimationFrame(runFit);
    setTimeout(runFit, 80);
  }

  function syncViewModeAvailability(dataset) {
    const caps = dataset
      ? (window.__CP_API__?.getCapabilities?.() || (() => {
          const hasSch = Boolean(dataset.schematic?.pages?.length);
          const hasPcb = Boolean((dataset.pcb?.layers?.length || 0) > 0 || (dataset.pcb?.profile?.length || 0) > 0 || (dataset.pcb?.components?.length || 0) > 0);
          const has3dModel = Boolean(dataset.model3d && dataset.model3d.meshes && dataset.model3d.meshes.length > 0);
          return { hasSch, hasPcb, has3d: has3dModel || hasPcb, has3dModel };
        })())
      : { hasSch: false, hasPcb: false, has3d: false, has3dModel: false };
    lastCaps = caps;
    const loadedCount = (caps.hasSch ? 1 : 0) + (caps.hasPcb ? 1 : 0) + (caps.has3d ? 1 : 0);
    const hasAnyFile = loadedCount >= 1;
    const allowSplit = loadedCount >= 2;
    if (viewSplitBtn) {
      viewSplitBtn.disabled = !allowSplit;
      viewSplitBtn.removeAttribute('title');
    }
    if (viewSchBtn) {
      viewSchBtn.disabled = !caps.hasSch;
      viewSchBtn.removeAttribute('title');
      viewSchBtn.setAttribute('aria-label', caps.hasSch ? 'Schematic' : 'Schematic, load Schematic (.ccz or .pdf) to enable');
    }
    if (viewPcbBtn) {
      viewPcbBtn.disabled = !caps.hasPcb;
      viewPcbBtn.removeAttribute('title');
      viewPcbBtn.setAttribute('aria-label', caps.hasPcb ? 'PCB layout' : 'PCB layout, load PCB (.ccz or Fabrication output file) to enable');
    }
    if (view3dBtn) {
      view3dBtn.disabled = !caps.has3d;
      view3dBtn.removeAttribute('title');
      view3dBtn.setAttribute('aria-label', caps.has3d ? '3D model' : '3D model, load PCB or 3D model file to enable');
    }
    if (viewArBtn) {
      viewArBtn.disabled = !hasAnyFile;
      viewArBtn.removeAttribute('title');
      viewArBtn.setAttribute('aria-label', hasAnyFile ? 'Live AR view' : 'Live AR view, load design files to enable');
    }
    if (modeOptSplit) modeOptSplit.disabled = !allowSplit;
    if (modeOptSch) modeOptSch.disabled = !caps.hasSch;
    if (modeOptPcb) modeOptPcb.disabled = !caps.hasPcb;
    if (modeOpt3d) modeOpt3d.disabled = !caps.has3d;
    if (modeOptAr) modeOptAr.disabled = !hasAnyFile;
    if (dataset && loadedCount > 0) {
      if (caps.hasSch && caps.hasPcb) {
        splitMainMode = 'sch';
        splitSecondaryMode = 'pcb';
        setViewMode('split');
      } else if (caps.hasSch && caps.has3dModel) {
        splitMainMode = 'sch';
        splitSecondaryMode = '3d';
        setViewMode('split');
      } else if (caps.hasPcb && caps.has3dModel) {
        splitMainMode = 'pcb';
        splitSecondaryMode = '3d';
        setViewMode('split');
      } else if (caps.has3dModel && !caps.hasSch && !caps.hasPcb) {
        splitMainMode = '3d';
        splitSecondaryMode = '3d';
        setViewMode('3d');
      } else if (caps.hasSch && !caps.hasPcb) {
        splitMainMode = 'sch';
        if (splitSecondaryMode === 'pcb' || splitSecondaryMode === 'sch') splitSecondaryMode = '3d';
        setViewMode('sch');
      } else if (caps.hasPcb && !caps.hasSch) {
        splitMainMode = 'pcb';
        splitSecondaryMode = '3d';
        setViewMode('pcb');
      } else {
        setViewMode('split', { skipFit: true, force: true });
      }
    } else {
      splitMainMode = 'sch';
      splitSecondaryMode = 'pcb';
      setViewMode('split', { skipFit: true, force: true });
    }
  }

  function setViewMode(mode, opts = {}) {
    const valid = mode === 'sch' || mode === 'pcb' || mode === '3d' || mode === 'ar' || mode === 'split';
    const m = valid ? mode : 'split';
    if (m === 'split' && viewSplitBtn?.disabled && !opts.force) return;
    if (m === 'sch' && viewSchBtn?.disabled && !opts.force) return;
    if (m === 'pcb' && viewPcbBtn?.disabled && !opts.force) return;
    if (m === '3d' && view3dBtn?.disabled && !opts.force) return;
    if (m === 'ar' && viewArBtn?.disabled && !opts.force) return;
    currentViewMode = m;
    closePaneModePopups();
    if (cpSplitEl) {
      cpSplitEl.setAttribute('data-view-mode', m);
      if (m === 'split' && cpLeftPane) {
        cpLeftPane.classList.add('resizing');
        cpLeftPane.style.flex = '0 0 50%';
        void cpLeftPane.offsetWidth;
        cpLeftPane.classList.remove('resizing');
        window.__CP_API__?.syncMainSplitter?.(cpSplitEl.getAttribute('data-split-dir') || lastSplitDir, 50);
      }
    }
    mountViewsForState();
    [
      [viewSplitBtn, 'split'],
      [viewSchBtn, 'sch'],
      [viewPcbBtn, 'pcb'],
      [view3dBtn, '3d'],
      [viewArBtn, 'ar'],
    ].forEach(([btn, key]) => {
      if (!btn) return;
      const on = key === m && !btn.disabled;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    const modeLabel = FULL_MODE[m] || 'Cross-probe';
    if (topbarModeLabel) topbarModeLabel.textContent = modeLabel;
    if (topbarModeBtn) topbarModeBtn.setAttribute('aria-label', `xprobe ${modeLabel}, change visualization mode`);
    [
      [modeOptSplit, 'split'],
      [modeOptSch, 'sch'],
      [modeOptPcb, 'pcb'],
      [modeOpt3d, '3d'],
      [modeOptAr, 'ar'],
    ].forEach(([opt, key]) => {
      if (!opt) return;
      const on = key === m && !opt.disabled;
      opt.classList.toggle('selected', on);
      opt.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    applySplitOrientation(false);
    if (opts.skipFit) triggerResize();
    else fitForViewMode(m);
  }

  if (viewSplitBtn) viewSplitBtn.addEventListener('click', () => { setViewMode('split'); collapseIfCompact(); });
  if (viewSchBtn) viewSchBtn.addEventListener('click', () => { setViewMode('sch'); collapseIfCompact(); });
  if (viewPcbBtn) viewPcbBtn.addEventListener('click', () => { setViewMode('pcb'); collapseIfCompact(); });
  if (view3dBtn) view3dBtn.addEventListener('click', () => { setViewMode('3d'); collapseIfCompact(); });
  if (viewArBtn) viewArBtn.addEventListener('click', () => { setViewMode('ar'); collapseIfCompact(); });

  if (topbarMenuBtn) {
    topbarMenuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      setExpanded(true);
    });
  }
  if (sidebarBackdrop) {
    sidebarBackdrop.addEventListener('click', () => setExpanded(false));
  }
  if (topbarModeBtn && topbarModePopup) {
    topbarModeBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = !topbarModePopup.classList.contains('open');
      closeTopbarPopups();
      if (willOpen) {
        topbarModePopup.classList.add('open');
        topbarModeBtn.setAttribute('aria-expanded', 'true');
      }
    });
    [modeOptSplit, modeOptSch, modeOptPcb, modeOpt3d, modeOptAr].forEach((opt) => {
      if (!opt) return;
      opt.addEventListener('click', (e) => {
        e.stopPropagation();
        if (opt.disabled) return;
        setViewMode(opt.dataset.topbarMode);
        closeTopbarPopups();
      });
    });
  }
  if (topbarMoreBtn && topbarMorePopup) {
    topbarMoreBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = !topbarMorePopup.classList.contains('open');
      closeTopbarPopups();
      if (willOpen) {
        topbarMorePopup.classList.add('open');
        topbarMoreBtn.setAttribute('aria-expanded', 'true');
      }
    });
    if (moreHowtoBtn) {
      moreHowtoBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        closeTopbarPopups();
        openHowto({ trigger: moreHowtoBtn, fallbackTrigger: [topbarMoreBtn, howtoBtn] });
      });
    }
    if (moreTermsBtn) {
      moreTermsBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        closeTopbarPopups();
        openTerms({ trigger: moreTermsBtn, fallbackTrigger: [topbarMoreBtn, addFilesBtn] });
      });
    }
  }
  document.addEventListener('click', (e) => {
    if (topbarModePopup && topbarModePopup.classList.contains('open') && topbarModeWrap && !topbarModeWrap.contains(e.target)) {
      closeTopbarPopups();
    }
    if (topbarMorePopup && topbarMorePopup.classList.contains('open') && topbarMoreWrap && !topbarMoreWrap.contains(e.target)) {
      closeTopbarPopups();
    }
    if (!e.target.closest?.('.cp-pane-mode-wrap')) {
      closePaneModePopups();
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeTopbarPopups();
      closePaneModePopups();
    }
  });
  window.addEventListener('resize', () => applySplitOrientation(true));
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', () => {
      applySplitOrientation(true);
      triggerResize();
    });
  }
  window.addEventListener('orientationchange', () => setTimeout(() => applySplitOrientation(true), 120));
  setViewMode('split', { skipFit: true });

  sidebar.addEventListener('transitionend', e => {
    if (e.propertyName === 'width') window.__CP_API__?.resizeAndRender();
  });

  if (brandLink) {
    brandLink.addEventListener('click', (e) => {
      if (!sidebar.classList.contains('expanded')) {
        e.preventDefault();
        setExpanded(true);
      }
    });
    brandLink.addEventListener('keydown', (e) => {
      if (!sidebar.classList.contains('expanded') && (e.key === 'Enter' || e.key === ' ')) {
        e.preventDefault();
        setExpanded(true);
      }
    });
  }
  if (collapseBtn) collapseBtn.addEventListener('click', () => setExpanded(false));

  const modalManager = window.__XPROBE_MODAL_MANAGER__;

  function openSearch(opts = {}) {
    if (!searchModal) return;
    if (modalManager) {
      if (!modalManager.isTopmost(searchModal)) {
        modalManager.closeAll({ except: searchModal });
        const openOpts = {
          fallbackTrigger: opts.fallbackTrigger || [searchBtn, searchBtnTop, topbarMenuBtn, addFilesBtn, topbarAddBtn],
          initialFocus: searchInput,
          onClose: closeSearch,
        };
        if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
          openOpts.trigger = opts.trigger;
        }
        modalManager.open(searchModal, openOpts);
      }
    } else {
      if (termsModal && termsModal.classList.contains('open')) closeTerms();
      if (addFilesModal && addFilesModal.classList.contains('open')) closeAddFiles();
      if (settingsModal && settingsModal.classList.contains('open')) closeSettings();
      if (howtoModal && howtoModal.classList.contains('open')) closeHowto();
      searchModal.classList.add('open');
    }
    cancelPendingSearchRender();
    renderSearchResults();
    if (searchInput) {
      searchInput.focus();
      searchInput.select();
      setTimeout(() => {
        if (!modalManager || modalManager.isTopmost(searchModal)) {
          searchInput.focus();
        }
      }, 40);
    }
  }
  function closeSearch(opts = {}) {
    if (!searchModal) return;
    cancelPendingSearchRender();
    if (modalManager) modalManager.close(searchModal, opts);
    else searchModal.classList.remove('open');
    activeResultIdx = -1;
    if (searchInput) {
      searchInput.setAttribute('aria-expanded', 'false');
      searchInput.removeAttribute('aria-activedescendant');
    }
  }

  if (searchBtn) searchBtn.addEventListener('click', () => { collapseIfCompact(); openSearch({ trigger: searchBtn, fallbackTrigger: [searchBtn, searchBtnTop, topbarMenuBtn] }); });
  if (searchBtnTop) searchBtnTop.addEventListener('click', () => { collapseIfCompact(); openSearch({ trigger: searchBtnTop, fallbackTrigger: [searchBtnTop, searchBtn, topbarMenuBtn] }); });
  if (searchClose) searchClose.addEventListener('click', () => closeSearch());
  if (searchModal) {
    searchModal.addEventListener('click', (e) => {
      if (e.target === searchModal) closeSearch();
    });
  }

  // ── THEME SELECTOR ─────────────────────────────────────────────────
  const osDarkMql = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  let currentThemeMode = 'auto';

  function isPapalHour(now = new Date()) {
    return now.getHours() === 21 && now.getMinutes() === 37;
  }

  function resolveTheme(mode) {
    if (mode === 'light' || mode === 'dark') return mode;
    if (isPapalHour()) return 'papal';
    return (osDarkMql && osDarkMql.matches) ? 'dark' : 'light';
  }

  function syncSegGroupRovingTabindex(groupEl) {
    if (!groupEl) return;
    const btns = Array.from(groupEl.querySelectorAll('.gem-seg-btn')).filter((b) => !b.disabled && !b.hidden);
    if (!btns.length) return;
    let activeIdx = btns.findIndex((b) => b.classList.contains('active'));
    if (activeIdx < 0) activeIdx = 0;
    btns.forEach((b, i) => b.setAttribute('tabindex', i === activeIdx ? '0' : '-1'));
  }

  function initAccessibleSegGroup(groupEl) {
    if (!groupEl) return;
    syncSegGroupRovingTabindex(groupEl);
    groupEl.addEventListener('keydown', (e) => {
      const btn = e.target && e.target.closest ? e.target.closest('.gem-seg-btn') : null;
      if (!btn || !groupEl.contains(btn)) return;
      if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      const btns = Array.from(groupEl.querySelectorAll('.gem-seg-btn')).filter((b) => !b.disabled && !b.hidden);
      const curIdx = btns.indexOf(btn);
      if (curIdx < 0 || !btns.length) return;
      let nextIdx = -1;
      if (e.key === 'ArrowRight') nextIdx = (curIdx + 1) % btns.length;
      else if (e.key === 'ArrowLeft') nextIdx = (curIdx - 1 + btns.length) % btns.length;
      else if (e.key === 'Home') nextIdx = 0;
      else if (e.key === 'End') nextIdx = btns.length - 1;
      else return;
      e.preventDefault();
      e.stopPropagation();
      const target = btns[nextIdx];
      target.click();
      syncSegGroupRovingTabindex(groupEl);
      target.focus();
    });
  }

  const shortcutsSegEl = document.getElementById('gem-shortcuts-seg');
  const themeSegEl = document.getElementById('gem-theme-seg');

  function applyTheme(mode, opts = {}) {
    const m = (mode === 'light' || mode === 'dark' || mode === 'auto') ? mode : 'auto';
    currentThemeMode = m;
    const effective = resolveTheme(m);
    document.documentElement.setAttribute('data-theme', effective);
    themeAutoBtn.classList.toggle('active', m === 'auto');
    themeLightBtn.classList.toggle('active', m === 'light');
    themeDarkBtn.classList.toggle('active', m === 'dark');
    themeAutoBtn.setAttribute('aria-pressed', String(m === 'auto'));
    themeLightBtn.setAttribute('aria-pressed', String(m === 'light'));
    themeDarkBtn.setAttribute('aria-pressed', String(m === 'dark'));
    syncSegGroupRovingTabindex(themeSegEl);
    if (!opts.skipPersist) {
      try { localStorage.setItem(THEME_KEY, m); } catch (_) {}
    }
    requestAnimationFrame(() => window.__CP_API__?.resizeAndRender());
  }

  initAccessibleSegGroup(themeSegEl);

  let initialThemeMode = 'auto';
  try {
    const savedTheme = localStorage.getItem(THEME_KEY);
    if (savedTheme === 'light' || savedTheme === 'dark' || savedTheme === 'auto') {
      initialThemeMode = savedTheme;
    }
  } catch (_) {}
  applyTheme(initialThemeMode, { skipPersist: true });

  if (osDarkMql) {
    const onOsThemeChange = () => {
      if (currentThemeMode === 'auto') applyTheme('auto', { skipPersist: true });
    };
    if (typeof osDarkMql.addEventListener === 'function') osDarkMql.addEventListener('change', onOsThemeChange);
    else if (typeof osDarkMql.addListener === 'function') osDarkMql.addListener(onOsThemeChange);
  }

  themeAutoBtn.addEventListener('click', () => applyTheme('auto'));
  themeLightBtn.addEventListener('click', () => applyTheme('light'));
  themeDarkBtn.addEventListener('click', () => applyTheme('dark'));

  setInterval(() => {
    if (currentThemeMode !== 'auto') return;
    if (resolveTheme('auto') !== document.documentElement.getAttribute('data-theme')) {
      applyTheme('auto', { skipPersist: true });
    }
  }, 10000);

  // ── ADD NEW FILES & SETTINGS MODALS ────────────────────────────────
  function openAddFiles(opts = {}) {
    if (!addFilesModal) return;
    if (modalManager) {
      const openOpts = {
        fallbackTrigger: opts.fallbackTrigger || [addFilesBtn, topbarAddBtn, topbarMenuBtn],
        initialFocus: opts.initialFocus !== undefined ? opts.initialFocus : dropzone,
        onClose: closeAddFiles,
      };
      if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
        openOpts.trigger = opts.trigger;
      }
      modalManager.open(addFilesModal, openOpts);
    } else {
      addFilesModal.classList.add('open');
    }
  }
  function closeAddFiles(opts = {}) {
    if (!addFilesModal) return;
    if (modalManager) modalManager.close(addFilesModal, opts);
    else addFilesModal.classList.remove('open');
  }
  if (addFilesBtn) addFilesBtn.addEventListener('click', () => { collapseIfCompact(); openAddFiles({ trigger: addFilesBtn, fallbackTrigger: [addFilesBtn, topbarAddBtn, topbarMenuBtn] }); });
  if (topbarAddBtn) topbarAddBtn.addEventListener('click', () => { closeTopbarPopups(); collapseIfCompact(); openAddFiles({ trigger: topbarAddBtn, fallbackTrigger: [topbarAddBtn, addFilesBtn] }); });
  if (addFilesX) addFilesX.addEventListener('click', () => closeAddFiles());
  if (addFilesModal) {
    addFilesModal.addEventListener('click', e => {
      if (e.target === addFilesModal) closeAddFiles();
    });
  }

  function openSettings(opts = {}) {
    if (!settingsModal) return;
    syncInstallUiState();
    if (modalManager) {
      const openOpts = {
        fallbackTrigger: opts.fallbackTrigger || [settingsBtn, topbarMenuBtn],
        onClose: closeSettings,
      };
      if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
        openOpts.trigger = opts.trigger;
      }
      modalManager.open(settingsModal, openOpts);
    } else {
      settingsModal.classList.add('open');
    }
  }
  function closeSettings(opts = {}) {
    if (!settingsModal) return;
    if (modalManager) modalManager.close(settingsModal, opts);
    else settingsModal.classList.remove('open');
  }
  settingsBtn.addEventListener('click', () => { collapseIfCompact(); openSettings({ trigger: settingsBtn, fallbackTrigger: [settingsBtn, topbarMenuBtn] }); });
  settingsX.addEventListener('click', () => closeSettings());
  settingsModal.addEventListener('click', e => {
    if (e.target === settingsModal) closeSettings();
  });
  const termsBtn = document.getElementById('gem-terms-btn');
  const termsModal = document.getElementById('gem-terms-modal');
  const termsX = document.getElementById('gem-terms-x');
  function openTerms(opts = {}) {
    if (!termsModal) return;
    termsModal.querySelectorAll('.gem-license-details[open]').forEach((el) => el.removeAttribute('open'));
    if (modalManager) {
      const openOpts = {
        fallbackTrigger: opts.fallbackTrigger || [termsBtn, dropzone, addFilesX, topbarMoreBtn, addFilesBtn],
        onClose: closeTerms,
      };
      if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
        openOpts.trigger = opts.trigger;
      }
      modalManager.open(termsModal, openOpts);
    } else {
      termsModal.classList.add('open');
    }
  }
  function closeTerms(opts = {}) {
    if (!termsModal) return;
    if (modalManager) modalManager.close(termsModal, opts);
    else termsModal.classList.remove('open');
  }
  if (termsBtn) termsBtn.addEventListener('click', () => openTerms({ trigger: termsBtn, fallbackTrigger: [termsBtn, dropzone, addFilesX, addFilesBtn] }));
  if (termsX) termsX.addEventListener('click', () => closeTerms());
  if (termsModal) {
    termsModal.addEventListener('click', e => {
      if (e.target === termsModal) closeTerms();
    });
  }
  // ── HOW-TO-USE MODAL (MODES / FILE COMBINATIONS / HOTKEYS) ──────────
  const howtoTabs = howtoModal ? Array.from(howtoModal.querySelectorAll('[data-howto-tab]')) : [];
  const howtoPanels = howtoModal ? Array.from(howtoModal.querySelectorAll('[data-howto-panel]')) : [];
  const howtoModeTrack = document.getElementById('howto-mode-track');
  const howtoModeCards = howtoModeTrack ? Array.from(howtoModeTrack.querySelectorAll('.howto-mode-card')) : [];
  const isMacPlatform = /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent);
  const modLabel = isMacPlatform ? '⌘' : 'Ctrl';
  const modPrefix = isMacPlatform ? '⌘' : 'Ctrl+';
  const altShiftLabel = isMacPlatform ? '⌥⇧' : 'Alt+⇧';
  const altShiftPrefix = isMacPlatform ? '⌥⇧' : 'Alt+⇧+';
  const altShiftName = isMacPlatform ? 'Option+Shift' : 'Alt+Shift';
  const howtoHotkeysIntro = document.getElementById('howto-hotkeys-intro');
  if (howtoModal) {
    howtoModal.querySelectorAll('.howto-mod-key').forEach((el) => {
      const suffix = el.getAttribute('data-mod-key') || '';
      const formattedSuffix = isMacPlatform ? suffix : suffix.replace(/⇧([A-Z])/g, '⇧+$1');
      el.textContent = `${modPrefix}${formattedSuffix}`;
    });
  }

  function syncShortcutUi(mode) {
    const m = (mode === 'alt-shift' || mode === 'off' || mode === 'standard') ? mode : 'standard';
    if (shortcutsStandardBtn) {
      shortcutsStandardBtn.classList.toggle('active', m === 'standard');
      shortcutsStandardBtn.setAttribute('aria-pressed', String(m === 'standard'));
    }
    if (shortcutsAltShiftBtn) {
      shortcutsAltShiftBtn.textContent = altShiftLabel;
      shortcutsAltShiftBtn.setAttribute('title', altShiftName);
      shortcutsAltShiftBtn.setAttribute('aria-label', altShiftName);
      shortcutsAltShiftBtn.classList.toggle('active', m === 'alt-shift');
      shortcutsAltShiftBtn.setAttribute('aria-pressed', String(m === 'alt-shift'));
    }
    if (shortcutsOffBtn) {
      shortcutsOffBtn.classList.toggle('active', m === 'off');
      shortcutsOffBtn.setAttribute('aria-pressed', String(m === 'off'));
    }
    syncSegGroupRovingTabindex(shortcutsSegEl);
    if (window.__XPROBE_SHORTCUTS__?.syncHints) {
      window.__XPROBE_SHORTCUTS__.syncHints(m);
    }
    try { window.__CP_API__?.syncDynamicShortcutTitles?.(); } catch (_) {}
    if (howtoModal) {
      howtoModal.querySelectorAll('.howto-single-key').forEach((el) => {
        const baseKey = el.getAttribute('data-single-key') || '';
        if (m === 'alt-shift') {
          el.textContent = `${altShiftPrefix}${baseKey}`;
          el.classList.remove('is-disabled');
          el.removeAttribute('aria-disabled');
          el.setAttribute('title', `${altShiftName}+${baseKey}`);
        } else if (m === 'off') {
          el.textContent = baseKey;
          el.classList.add('is-disabled');
          el.setAttribute('aria-disabled', 'true');
          el.setAttribute('title', 'Single-key shortcuts are Off in Settings');
        } else {
          el.textContent = baseKey;
          el.classList.remove('is-disabled');
          el.removeAttribute('aria-disabled');
          el.removeAttribute('title');
        }
      });
    }
    if (howtoHotkeysIntro) {
      if (m === 'alt-shift') {
        howtoHotkeysIntro.textContent = `Single-key shortcuts need ${altShiftLabel} (${altShiftName}). Change shortcut mode in Settings.`;
      } else if (m === 'off') {
        howtoHotkeysIntro.textContent = `Single-key shortcuts are Off in Settings. Non-character keys (Esc, F1, Home, PgUp/PgDn, ⇧+arrows) and ${modLabel} shortcuts stay active.`;
      } else {
        howtoHotkeysIntro.textContent = 'Pane-local single-key shortcuts operate on the focused pane. Change shortcut mode in Settings.';
      }
    }
    const isTouch = isTouchMobilePlatform();
    const nextAddTip = isTouch || m === 'off'
      ? 'Add files'
      : (m === 'alt-shift' ? `Add files (${altShiftPrefix}A)` : 'Add files (A)');
    if (addFilesTip) addFilesTip.textContent = nextAddTip;
    if (addFilesBtn) {
      addFilesBtn.setAttribute('aria-label', nextAddTip);
      if (m === 'off') addFilesBtn.removeAttribute('aria-keyshortcuts');
      else if (m === 'alt-shift') addFilesBtn.setAttribute('aria-keyshortcuts', 'Alt+Shift+a');
      else addFilesBtn.setAttribute('aria-keyshortcuts', 'a');
    }
    if (topbarAddBtn) topbarAddBtn.setAttribute('title', nextAddTip);
  }

  function applyShortcutMode(mode, opts = {}) {
    const m = (mode === 'alt-shift' || mode === 'off' || mode === 'standard') ? mode : 'standard';
    if (window.__XPROBE_SHORTCUTS__) {
      window.__XPROBE_SHORTCUTS__.setMode(m);
    }
    syncShortcutUi(m);
    if (!opts.skipPersist) {
      try { localStorage.setItem(SHORTCUT_MODE_KEY, m); } catch (_) {}
    }
  }

  let initialShortcutMode = window.__XPROBE_SHORTCUTS__ ? window.__XPROBE_SHORTCUTS__.getMode() : 'standard';
  try {
    const savedShortcutMode = localStorage.getItem(SHORTCUT_MODE_KEY);
    if (savedShortcutMode === 'standard' || savedShortcutMode === 'alt-shift' || savedShortcutMode === 'off') {
      initialShortcutMode = savedShortcutMode;
    }
  } catch (_) {}
  applyShortcutMode(initialShortcutMode, { skipPersist: true });

  if (shortcutsStandardBtn) shortcutsStandardBtn.addEventListener('click', () => applyShortcutMode('standard'));
  if (shortcutsAltShiftBtn) shortcutsAltShiftBtn.addEventListener('click', () => applyShortcutMode('alt-shift'));
  if (shortcutsOffBtn) shortcutsOffBtn.addEventListener('click', () => applyShortcutMode('off'));
  initAccessibleSegGroup(shortcutsSegEl);

  let howtoStep = 0;

  if (howtoModeTrack) {
    howtoModeCards.forEach((card) => {
      card.addEventListener('click', () => {
        const sel = window.getSelection?.();
        if (sel && String(sel).trim()) return;
        const trackRect = howtoModeTrack.getBoundingClientRect();
        const cardRect = card.getBoundingClientRect();
        if (cardRect.left < trackRect.left + 4 || cardRect.right > trackRect.right - 4) {
          const baseOffset = howtoModeCards[0].offsetLeft;
          howtoModeTrack.scrollTo({
            left: Math.max(0, card.offsetLeft - baseOffset),
            behavior: 'smooth',
          });
        }
      });
    });
  }

  const howtoTablistEl = howtoModal ? howtoModal.querySelector('.howto-tabs') : null;
  const howtoTablist = typeof window.initAccessibleTablist === 'function'
    ? window.initAccessibleTablist(howtoTablistEl, {
        getKey: (tab) => tab.dataset.howtoTab,
        onActivate: (_key, normIdx) => {
          howtoStep = normIdx;
          const body = howtoModal?.querySelector('.howto-body');
          if (body) body.scrollTop = 0;
          if (howtoStep === 0 && howtoModeTrack) {
            howtoModeTrack.scrollLeft = 0;
          }
        },
      })
    : null;

  function goToHowtoStep(idx) {
    if (howtoTablist) {
      howtoTablist.activateByIndex(idx, false);
      return;
    }
    const count = howtoTabs.length || 3;
    howtoStep = ((idx % count) + count) % count;
    howtoTabs.forEach((tab, i) => {
      const isAct = i === howtoStep;
      tab.classList.toggle('active', isAct);
      tab.setAttribute('aria-selected', String(isAct));
      tab.setAttribute('tabindex', isAct ? '0' : '-1');
    });
    howtoPanels.forEach((p, i) => p.classList.toggle('active', i === howtoStep));
    const body = howtoModal?.querySelector('.howto-body');
    if (body) body.scrollTop = 0;
    if (howtoStep === 0 && howtoModeTrack) {
      howtoModeTrack.scrollLeft = 0;
    }
  }

  function openHowto(opts = {}) {
    if (!howtoModal) return;
    goToHowtoStep(0);
    if (modalManager) {
      const openOpts = {
        fallbackTrigger: opts.fallbackTrigger || [howtoBtn, topbarMoreBtn, topbarMenuBtn],
        onClose: closeHowto,
      };
      if (opts && Object.prototype.hasOwnProperty.call(opts, 'trigger')) {
        openOpts.trigger = opts.trigger;
      }
      modalManager.open(howtoModal, openOpts);
    } else {
      howtoModal.classList.add('open');
    }
  }
  function closeHowto(opts = {}) {
    if (!howtoModal) return;
    if (modalManager) modalManager.close(howtoModal, opts);
    else howtoModal.classList.remove('open');
  }
  if (howtoBtn) howtoBtn.addEventListener('click', () => { collapseIfCompact(); openHowto({ trigger: howtoBtn, fallbackTrigger: [howtoBtn, topbarMoreBtn, topbarMenuBtn] }); });
  if (howtoX) howtoX.addEventListener('click', () => closeHowto());
  if (howtoModal) {
    howtoModal.addEventListener('click', e => {
      if (e.target === howtoModal) closeHowto();
    });
  }
  window.addEventListener('keydown', e => {
    const howtoIsTop = modalManager ? modalManager.isTopmost(howtoModal) : Boolean(howtoModal && howtoModal.classList.contains('open'));
    if (howtoIsTop) {
      const inHowtoTabs = e.target && e.target.closest && e.target.closest('.howto-tabs');
      if (!inHowtoTabs && !e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
        if (e.key === 'ArrowRight') {
          e.preventDefault();
          goToHowtoStep(howtoStep + 1);
          return;
        }
        if (e.key === 'ArrowLeft') {
          e.preventDefault();
          goToHowtoStep(howtoStep - 1);
          return;
        }
      }
    }
    if (e.key === 'Escape' && ((topbarModePopup && topbarModePopup.classList.contains('open')) || (topbarMorePopup && topbarMorePopup.classList.contains('open')))) {
      e.preventDefault();
      e.stopImmediatePropagation();
      closeTopbarPopups();
      return;
    }
    if (e.key === 'Escape' && isCompactViewport() && sidebar.classList.contains('expanded')) {
      e.preventDefault();
      e.stopImmediatePropagation();
      setExpanded(false);
      return;
    }
    const primaryMod = isMacPlatform ? (e.metaKey && !e.ctrlKey) : (e.ctrlKey && !e.metaKey);
    if (primaryMod && !e.altKey && e.key && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      e.stopPropagation();
      openSearch();
      return;
    }
    if (e.key || e.code) {
      const ae = document.activeElement;
      if (ae && (['INPUT', 'SELECT', 'TEXTAREA'].includes(ae.tagName) || ae.isContentEditable)) return;
      const anyModalOpen = Boolean(
        (modalManager && modalManager.hasOpenModal()) ||
        (addFilesModal && addFilesModal.classList.contains('open')) ||
        (settingsModal && settingsModal.classList.contains('open')) ||
        (searchModal && searchModal.classList.contains('open')) ||
        (howtoModal && howtoModal.classList.contains('open')) ||
        (termsModal && termsModal.classList.contains('open')) ||
        document.getElementById('gem-ar-setup-modal')?.classList.contains('open') ||
        document.getElementById('ds-lightbox')?.classList.contains('open')
      );
      if (anyModalOpen) return;
      // F1 is a non-character function key and stays active in all shortcut modes
      if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key === 'F1') {
        e.preventDefault();
        e.stopPropagation();
        closeTopbarPopups();
        collapseIfCompact();
        openHowto();
        return;
      }
      const shortcutsApi = window.__XPROBE_SHORTCUTS__;
      const sk = shortcutsApi ? shortcutsApi.resolveSingleKey(e) : '';
      if (!sk) return;
      if (sk === 'a') {
        e.preventDefault();
        e.stopPropagation();
        closeTopbarPopups();
        collapseIfCompact();
        openAddFiles();
        return;
      }
      if (sk === '?') {
        e.preventDefault();
        e.stopPropagation();
        closeTopbarPopups();
        collapseIfCompact();
        openHowto();
        return;
      }
      const modeMap = { '1': 'split', '2': 'sch', '3': 'pcb', '4': '3d', '5': 'ar' };
      if (modeMap[sk]) {
        e.preventDefault();
        e.stopPropagation();
        closeTopbarPopups();
        setViewMode(modeMap[sk]);
      }
    }
  }, true);

  // ── DESIGN FILE LOADER & OFFLINE PROCESSOR ─────────────────────────
  const ORIGINAL_SLOTS = [
    { key: 'sch', label: 'SCH PDF', desc: 'SCH PDF (*.pdf)' },
    { key: 'odb', label: 'Fabrication', desc: 'Fabrication output file' },
    { key: 'bom', label: 'BOM', desc: 'BOM (*.xlsx)' },
    { key: 'netlist', label: 'Netlist', desc: 'Netlist file' },
    { key: 'model3d', label: '3D Model', desc: '3D Model (optional)', optional: true },
  ];
  const VISECAD_SLOTS = [
    { key: 'schCcz', label: 'SCH CCZ', desc: 'VisECAD Schematic (*_SCH.ccz)' },
    { key: 'pcbCcz', label: 'PCB CCZ', desc: 'VisECAD PCB (*_PCB.ccz)' },
    { key: 'model3d', label: '3D Model', desc: '3D Model (optional)', optional: true },
  ];
  const DEFAULT_DROP_HINT =
    '<strong>Supported file sets</strong> (add together or one by one):' +
    '<div class="gem-hint-modes">' +
    '<div>&bull; <strong>VisECAD:</strong> <code>*_SCH.ccz</code> + <code>*_PCB.ccz</code> for Cross-Probe, or <strong>either standalone <code>*.ccz</code> file</strong> <em>(3D model optional)</em></div>' +
    '<div>&bull; <strong>Generic:</strong> <code>*_SCH .pdf</code> + <code>Fabrication output file</code> for Cross-Probe <em>(BOM, netlist &amp; 3D model optional)</em>, <code>SCH .pdf</code> + <code>Netlist</code> for SCH-only, or standalone PCB</div>' +
    '<div>&bull; <strong>3D Model <em>(optional)</em>:</strong> <code>.glb/.gltf</code>, <code>.step/.stpz</code>, <code>.u3d</code>, <code>3D .pdf</code>, <code>.wrl</code>, <code>.ply</code>, <code>.stl</code>, <code>.brep</code>, <code>.xao</code>, <code>.emn/.emp</code> — standalone or cross-probed with SCH / PCB</div>' +
    '</div>';

  let stagedFiles = { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null };
  let isProcessingFolder = false;

  function getActiveMode(filesObj) {
    if (filesObj && (filesObj.schCcz || filesObj.pcbCcz)) return 'visecad';
    if (filesObj && (filesObj.sch || filesObj.odb || filesObj.bom || filesObj.netlist || filesObj.model3d)) return 'original';
    return 'empty';
  }

  function getActiveSlots(filesObj) {
    const mode = getActiveMode(filesObj);
    if (mode === 'visecad') {
      const slots = [...VISECAD_SLOTS];
      if (filesObj.bom) slots.push({ key: 'bom', label: 'BOM (opt)', desc: 'Optional BOM (*.xlsx)', optional: true });
      if (filesObj.netlist) slots.push({ key: 'netlist', label: 'Netlist (opt)', desc: 'Optional Netlist', optional: true });
      return slots;
    }
    return ORIGINAL_SLOTS;
  }

  function setDropzoneReady(isReady, readyTitle = '') {
    if (!dropzone) return;
    dropzone.classList.toggle('is-ready', !!isReady);
    if (dropzoneIconUpload) dropzoneIconUpload.hidden = !!isReady;
    if (dropzoneIconReady) dropzoneIconReady.hidden = !isReady;
    if (dropzoneTitle) {
      dropzoneTitle.textContent = isReady
        ? (readyTitle || 'Design files ready')
        : 'Drag and drop design files here, or click to select files';
    }
  }

  function getStagedSummary(filesObj) {
    const mode = getActiveMode(filesObj);
    const reqSlots = (mode === 'visecad' ? VISECAD_SLOTS : ORIGINAL_SLOTS).filter((s) => !s.optional);
    const missing = [];
    const missingLabels = [];
    let count = 0;
    for (const s of reqSlots) {
      if (filesObj && filesObj[s.key]) {
        count++;
      } else {
        missing.push(s.desc);
        missingLabels.push(s.label);
      }
    }
    const fullReady = mode !== 'empty' && count === reqSlots.length;
    let singleReady = null;
    if (!fullReady && mode === 'visecad') {
      if (filesObj.schCcz && !filesObj.pcbCcz) singleReady = 'visecad-sch';
      else if (filesObj.pcbCcz && !filesObj.schCcz) singleReady = 'visecad-pcb';
    } else if (!fullReady && mode === 'original') {
      if (filesObj.sch && filesObj.odb) singleReady = 'original-partial-cross';
      else if (filesObj.sch && !filesObj.odb && filesObj.netlist) singleReady = 'original-sch';
      else if (filesObj.odb && !filesObj.sch) singleReady = 'original-pcb';
      else if (filesObj.model3d && !filesObj.sch && !filesObj.odb) singleReady = 'model-3d';
    }
    return {
      mode,
      total: reqSlots.length,
      count,
      ok: fullReady,
      fullReady,
      singleReady,
      missing,
      missingLabels,
    };
  }

  function isOptionalSlot(filesObj, key) {
    if (!filesObj) return false;
    if (key === 'model3d') return true;
    if (filesObj.schCcz && !filesObj.pcbCcz && key === 'pcbCcz') return true;
    if (filesObj.pcbCcz && !filesObj.schCcz && key === 'schCcz') return true;
    if (filesObj.sch && filesObj.odb && (key === 'bom' || key === 'netlist')) return true;
    if (filesObj.sch && !filesObj.odb && filesObj.netlist && (key === 'odb' || key === 'bom')) return true;
    if (filesObj.sch && !filesObj.odb && !filesObj.netlist && key === 'bom') return true;
    if (filesObj.odb && !filesObj.sch && (key === 'sch' || key === 'bom' || key === 'netlist')) return true;
    if (filesObj.model3d && !filesObj.sch && !filesObj.odb && (key === 'sch' || key === 'odb' || key === 'bom' || key === 'netlist')) return true;
    return false;
  }

  function renderChecklistHtml(filesObj, allowRemove = true) {
    const slots = getActiveSlots(filesObj);
    return `<div class="gem-chk-grid">${slots.map(({ key, label }) => {
      const f = filesObj ? filesObj[key] : null;
      const ok = !!f;
      const opt = !ok && isOptionalSlot(filesObj, key);
      const cls = ok ? 'ok' : (opt ? 'opt' : 'missing');
      const val = ok ? f.name : (opt ? 'OPTIONAL' : 'MISSING');
      const rmBtn = ok && allowRemove && !isProcessingFolder
        ? `<button type="button" class="gem-chk-rm" data-slot="${key}" title="Remove selected ${label}" aria-label="Remove selected ${label}">&times;</button>`
        : '';
      return `<div class="gem-chk-item ${cls}"><span class="gem-chk-lbl">${label}</span><span class="gem-chk-val" title="${esc(val)}">${esc(val)}</span>${rmBtn}</div>`;
    }).join('')}</div>`;
  }

  function buildCceWarningHtml(cceFiles) {
    if (!cceFiles || !cceFiles.length) return '';
    const names = cceFiles.map((f) => `<code>${esc(f.name)}</code>`).join(', ');
    return (
      `<div class="gem-alert-warn">` +
      `<strong>Encrypted VisECAD file detected (${names}):</strong> <code>.cce</code> files are encrypted and cannot be read directly.<br/>` +
      `<strong>Recommended:</strong> Load the unencrypted <strong><code>*_SCH.ccz</code> / <code>*_PCB.ccz</code></strong> files instead <em>(pair for Cross-Probe, or either one for single-pane mode)</em>.` +
      `</div>`
    );
  }

  function buildCceWarningText(cceFiles) {
    if (!cceFiles || !cceFiles.length) return '';
    const names = cceFiles.map((f) => f.name).join(', ');
    return `Encrypted VisECAD file detected (${names}): .cce files are encrypted and cannot be read directly. Load unencrypted *_SCH.ccz or *_PCB.ccz files instead.`;
  }

  function buildStandaloneSchWarningHtml(filesObj) {
    if (!filesObj || !filesObj.sch || filesObj.odb || filesObj.netlist || filesObj.schCcz || filesObj.pcbCcz) return '';
    return (
      `<div class="gem-alert-warn" role="alert">` +
      `<strong>Connectivity source required for <code>${esc(filesObj.sch.name)}</code>:</strong> A standalone schematic PDF lacks verified pin-to-net connectivity and cannot be loaded by itself.<br/>` +
      `<strong>Add a companion file:</strong> Drop a supported <strong>Netlist</strong> (<code>EDIF</code>, <code>KiCad</code>, <code>OrCAD PCB II</code>, <code>Allegro</code>, <code>CADSTAR</code>, <code>PADS</code>, <code>IPC-D-356</code>) or <strong>Fabrication</strong> file (<code>ODB++</code>, <code>IPC-2581</code>, <code>GenCAD</code>) above to enable loading.` +
      `</div>`
    );
  }

  function renderStagedStatus(extraAlertHtml = '', opts = {}) {
    const summary = getStagedSummary(stagedFiles);
    let readyTitle = '';
    if (summary.fullReady) {
      readyTitle = summary.mode === 'visecad' ? 'Both VisECAD CCZ files ready' : 'All 4 design artifacts ready';
    } else if (summary.singleReady === 'visecad-sch') {
      readyTitle = 'VisECAD SCH CCZ ready (SCH-only or add PCB CCZ)';
    } else if (summary.singleReady === 'visecad-pcb') {
      readyTitle = 'VisECAD PCB CCZ ready (PCB-only or add SCH CCZ)';
    } else if (summary.singleReady === 'original-sch') {
      readyTitle = 'Schematic PDF + Netlist ready (SCH-only or add Fabrication output file)';
    } else if (summary.singleReady === 'original-pcb') {
      readyTitle = 'Fabrication output file ready (PCB-only or add SCH)';
    } else if (summary.singleReady === 'original-partial-cross') {
      readyTitle = 'SCH + Fabrication output file ready for Cross-Probe';
    } else if (summary.singleReady === 'model-3d') {
      readyTitle = '3D model ready (standalone 3D or add SCH / PCB)';
    }
    const isDropReady = summary.fullReady || Boolean(summary.singleReady);
    setDropzoneReady(isDropReady, readyTitle);

    if (summary.mode === 'empty') {
      folderStatus.classList.remove('is-actionable');
      folderStatus.innerHTML = DEFAULT_DROP_HINT + extraAlertHtml;
      if (!opts.skipAnnounce && opts.announceEmpty) {
        window.announceStatus?.(opts.announceEmpty, { politeness: 'polite', dedupeKey: 'add-files-stage' });
      }
      return;
    }

    const remaining = summary.total - summary.count;
    const checklistHtml = renderChecklistHtml(stagedFiles, true);
    const schWarnHtml = buildStandaloneSchWarningHtml(stagedFiles);
    const canProcess = Boolean(summary.fullReady || summary.singleReady);

    let headerHtml = '';
    let stageAnnouncement = '';
    if (summary.fullReady) {
      headerHtml = `<strong style="color:var(--gem-ink);">Ready to load</strong> &mdash; select Load files to start processing:`;
      stageAnnouncement = `Ready to load: ${readyTitle}. Use the Load files button to start processing.`;
    } else if (summary.singleReady === 'visecad-sch') {
      headerHtml = `<strong style="color:var(--gem-ink);">Schematic-only ready</strong> &mdash; select Load files, or drop <code>*_PCB.ccz</code> above for Cross-Probe:`;
      stageAnnouncement = `Schematic-only ready: ${readyTitle}. Use the Load files button to load, or add a PCB CCZ file for Cross-Probe.`;
    } else if (summary.singleReady === 'visecad-pcb') {
      headerHtml = `<strong style="color:var(--gem-ink);">PCB-only ready</strong> &mdash; select Load files, or drop <code>*_SCH.ccz</code> above for Cross-Probe:`;
      stageAnnouncement = `PCB-only ready: ${readyTitle}. Use the Load files button to load, or add a schematic CCZ file for Cross-Probe.`;
    } else if (summary.singleReady === 'original-sch') {
      headerHtml = `<strong style="color:var(--gem-ink);">Schematic-only ready</strong> &mdash; select Load files, or drop optional files above:`;
      stageAnnouncement = `Schematic-only ready: ${readyTitle}. Use the Load files button to load, or add optional files.`;
    } else if (summary.singleReady === 'original-pcb') {
      headerHtml = `<strong style="color:var(--gem-ink);">PCB-only ready</strong> &mdash; select Load files, or drop <code>SCH .pdf</code> above for Cross-Probe:`;
      stageAnnouncement = `PCB-only ready: ${readyTitle}. Use the Load files button to load, or add a schematic PDF for Cross-Probe.`;
    } else if (summary.singleReady === 'original-partial-cross') {
      headerHtml = `<strong style="color:var(--gem-ink);">Cross-Probe ready</strong> &mdash; select Load files, or add optional files above:`;
      stageAnnouncement = `Cross-Probe ready: ${readyTitle}. Use the Load files button to load, or add optional files.`;
    } else if (summary.singleReady === 'model-3d') {
      headerHtml = `<strong style="color:var(--gem-ink);">3D Model ready</strong> &mdash; select Load files, or drop <code>SCH</code> / <code>PCB</code> above for Cross-Probe:`;
      stageAnnouncement = `3D Model ready: ${readyTitle}. Use the Load files button to load, or add schematic or PCB files.`;
    } else if (schWarnHtml) {
      headerHtml = `<strong style="color:var(--gem-ink);">Connectivity source required</strong> &mdash; add a Netlist or Fabrication file to enable loading:`;
      stageAnnouncement = `Connectivity source required for ${stagedFiles.sch.name}. A standalone schematic PDF lacks verified pin-to-net connectivity. Add a supported Netlist (EDIF, KiCad, OrCAD PCB II, Allegro, CADSTAR, PADS, IPC-D-356) or Fabrication file (ODB++, IPC-2581, GenCAD) to enable loading.`;
    } else {
      headerHtml = `<strong>${summary.count} of ${summary.total} ${summary.mode === 'visecad' ? 'VisECAD' : 'design'} files staged</strong>` +
        (remaining > 0 ? ` &mdash; add ${remaining} more to enable loading:` : ':');
      stageAnnouncement = `${summary.count} of ${summary.total} ${summary.mode === 'visecad' ? 'VisECAD' : 'design'} files staged.` +
        (remaining > 0 ? ` Add ${remaining} more to enable loading.` : '');
    }

    folderStatus.classList.toggle('is-actionable', canProcess);

    const loadBtnHtml = canProcess
      ? `<button type="button" class="gem-btn gem-btn-primary gem-btn-sm gem-load-staged-btn" id="gem-load-staged-btn">Load files</button>`
      : '';
    const headBlockHtml = canProcess
      ? `<div class="gem-folder-status-head"><div class="gem-folder-status-msg">${headerHtml}</div>${loadBtnHtml}</div>`
      : headerHtml;

    folderStatus.innerHTML =
      headBlockHtml +
      checklistHtml +
      schWarnHtml +
      extraAlertHtml;

    if (!opts.skipAnnounce && stageAnnouncement) {
      window.announceStatus?.(stageAnnouncement, { politeness: 'polite', dedupeKey: 'add-files-stage' });
    }
  }

  if (folderStatus) {
    const triggerProcessIfReady = () => {
      if (isProcessingFolder) return;
      const summary = getStagedSummary(stagedFiles);
      if (summary.fullReady || summary.singleReady) {
        processStagedFiles(summary);
      }
    };
    folderStatus.addEventListener('click', (e) => {
      const rmBtn = e.target.closest('.gem-chk-rm');
      if (rmBtn) {
        if (isProcessingFolder) return;
        const slot = rmBtn.getAttribute('data-slot');
        if (slot && Object.prototype.hasOwnProperty.call(stagedFiles, slot)) {
          stagedFiles[slot] = null;
          renderStagedStatus('', { announceEmpty: 'Staged file removed. No design files staged.' });
        }
        return;
      }
      const loadBtn = e.target.closest('.gem-load-staged-btn');
      if (loadBtn) {
        triggerProcessIfReady();
      }
    });
  }

  async function extractDroppedFiles(dataTransfer) {
    // Snapshot files and FileSystemEntry handles synchronously before any await:
    // browsers clear DataTransfer.items / .files once the drop handler yields.
    const fallbackFiles = Array.from(dataTransfer?.files || []);
    const items = dataTransfer?.items ? Array.from(dataTransfer.items) : [];
    const hasEntries = items.some((it) => typeof it.webkitGetAsEntry === 'function');
    if (!hasEntries) {
      return fallbackFiles;
    }
    const syncEntries = [];
    const syncDirectFiles = [];
    for (const item of items) {
      if (item.kind !== 'file') continue;
      let entry = null;
      try { entry = item.webkitGetAsEntry(); } catch (_) { entry = null; }
      if (entry) {
        syncEntries.push(entry);
      } else {
        const f = item.getAsFile?.();
        if (f) syncDirectFiles.push(f);
      }
    }
    const collected = [...syncDirectFiles];
    const readFileEntry = (entry) => new Promise((resolve) => {
      entry.file((f) => resolve(f), () => resolve(null));
    });
    const readDirEntries = (dirEntry) => new Promise((resolve) => {
      const reader = dirEntry.createReader();
      const all = [];
      const pump = () => {
        reader.readEntries((batch) => {
          if (!batch.length) resolve(all);
          else { all.push(...batch); pump(); }
        }, () => resolve(all));
      };
      pump();
    });
    const walkEntry = async (entry, depth = 0) => {
      if (!entry || depth > 8) return;
      if (entry.isFile) {
        const f = await readFileEntry(entry);
        if (f) collected.push(f);
      } else if (entry.isDirectory) {
        const children = await readDirEntries(entry);
        for (const child of children) {
          await walkEntry(child, depth + 1);
        }
      }
    };
    for (const entry of syncEntries) {
      await walkEntry(entry, 0);
    }
    return collected.length >= fallbackFiles.length ? collected : fallbackFiles;
  }

  if (dropzone && directFilesInput) {
    const triggerBrowse = () => {
      if (isProcessingFolder) return;
      directFilesInput.value = '';
      directFilesInput.click();
    };
    dropzone.addEventListener('click', triggerBrowse);
    dropzone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        triggerBrowse();
      }
    });
    let dragDepth = 0;
    dropzone.addEventListener('dragenter', (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (isProcessingFolder) return;
      dragDepth++;
      dropzone.classList.add('is-dragover');
    });
    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (!isProcessingFolder && e.dataTransfer) {
        e.dataTransfer.dropEffect = 'copy';
      }
    });
    dropzone.addEventListener('dragleave', (e) => {
      e.preventDefault();
      e.stopPropagation();
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) dropzone.classList.remove('is-dragover');
    });
    dropzone.addEventListener('drop', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      dragDepth = 0;
      dropzone.classList.remove('is-dragover');
      if (isProcessingFolder) return;
      const dropped = await extractDroppedFiles(e.dataTransfer);
      handleSelectedFiles(dropped);
    });
  }
  if (addFilesModal) {
    addFilesModal.addEventListener('dragover', (e) => e.preventDefault());
    addFilesModal.addEventListener('drop', (e) => e.preventDefault());
  }
  if (settingsModal) {
    settingsModal.addEventListener('dragover', (e) => e.preventDefault());
    settingsModal.addEventListener('drop', (e) => e.preventDefault());
  }

  let processorModulePromise = null;
  function loadOfflineProcessor() {
    if (window.__XPROBE_PROCESSOR__) {
      return Promise.resolve(window.__XPROBE_PROCESSOR__);
    }
    if (!processorModulePromise) {
      processorModulePromise = new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = './processor.js';
        s.async = true;
        s.onload = () => {
          if (window.__XPROBE_PROCESSOR__) {
            resolve(window.__XPROBE_PROCESSOR__);
          } else {
            reject(new Error('Offline processor did not initialize.'));
          }
        };
        s.onerror = () => reject(new Error('Failed to load ./processor.js'));
        document.head.appendChild(s);
      });
    }
    return processorModulePromise;
  }

  async function processStagedFiles(summary) {
    if (isProcessingFolder) return;
    const proc = await loadOfflineProcessor().catch((err) => {
      const errMsg = `Offline processor module could not be loaded: ${err?.message || err}`;
      folderStatus.innerHTML = `<div class="gem-alert-err">${esc(errMsg)}</div>`;
      window.announceStatus?.(errMsg, { politeness: 'assertive', dedupeKey: 'add-files-error' });
      return null;
    });
    if (!proc) return;

    const modeTitle = summary.singleReady
      ? (summary.singleReady === 'model-3d' ? '3D Model file' : summary.singleReady.includes('sch') ? 'Schematic-only files' : summary.singleReady.includes('pcb') ? 'PCB-only files' : 'Cross-Probe files')
      : (summary.mode === 'visecad' ? 'VisECAD CCZ files' : 'design files');
    setDropzoneReady(true, `Processing ${modeTitle}...`);
    isProcessingFolder = true;
    if (folderStatus) {
      folderStatus.classList.remove('is-actionable');
    }
    if (dropzone) {
      dropzone.classList.add('is-disabled');
      dropzone.setAttribute('aria-disabled', 'true');
    }
    const checklistHtml = renderChecklistHtml(stagedFiles, false);
    const setProgress = (msg) => {
      folderStatus.innerHTML =
        `Processing ${modeTitle}:` +
        checklistHtml +
        `<div class="gem-progress-wrap"><span class="gem-spinner"></span><span>${esc(msg)}</span></div>`;
      window.announceStatus?.(`Processing ${modeTitle}: ${msg}`, { politeness: 'polite', dedupeKey: 'add-files-progress', minIntervalMs: 300 });
    };
    setProgress('Starting offline design processor...');

    try {
      await clearEngineeringFilesLocalData();
      const filesToProcess = { ...stagedFiles };
      const dataset = await proc.processDesignFilesOffline(filesToProcess, setProgress);
      window.__CP_API__?.loadDataset(dataset);
      syncViewModeAvailability(dataset);
      searchInput.value = '';
      renderSearchResults();
      const compCnt = Math.max(dataset.pcb?.components?.length || 0, Object.keys(dataset.bom || {}).length);
      const netCnt = Math.max(
        (dataset.pcb?.nets || []).filter((n) => n && n !== '$NONE$').length,
        Object.keys(dataset.edif_nets || {}).length
      );
      const pgCnt = dataset.schematic?.pages?.length || 0;
      const scopeLbl = dataset.view_scope === 'sch'
        ? 'Schematic-only'
        : dataset.view_scope === 'pcb'
          ? 'PCB-only'
          : dataset.view_scope === '3d'
            ? '3D Model'
            : 'Cross-Probe';
      const derivedNote = dataset._derived?.opfsSaved && dataset._derived?.path
        ? ` · Saved locally in browser storage (<code>${esc(dataset._derived.path)}/</code>)`
        : ' · Held in RAM for this session — never uploaded or written to disk';
      stagedFiles = { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null };
      const modelNote = dataset.model3d ? `, 3D ${dataset.model3d.format} (${dataset.model3d.stats.triangles.toLocaleString()} tris)` : '';
      folderStatus.innerHTML =
        `<strong style="color:var(--gem-ink);">Processed &amp; loaded <code>${esc(dataset.design_id)}</code> (${scopeLbl})</strong> ` +
        `(${compCnt} components, ${netCnt} nets, ${pgCnt} schematic sheet(s)${modelNote})${derivedNote}.` +
        renderChecklistHtml(filesToProcess, false);
      window.announceStatus?.(
        `Processed and loaded ${dataset.design_id} (${scopeLbl}): ${compCnt} components, ${netCnt} nets, ${pgCnt} schematic sheets.`,
        { politeness: 'polite', dedupeKey: 'add-files-success' }
      );
      setTimeout(() => closeAddFiles(), 350);
    } catch (err) {
      const errMsg = `Processing error: ${err?.message || err}`;
      folderStatus.innerHTML =
        `Failed while processing files:` +
        renderChecklistHtml(stagedFiles, true) +
        `<div class="gem-alert-err"><strong>Processing error:</strong> ${esc(err?.message || err)}</div>`;
      window.announceStatus?.(errMsg, { politeness: 'assertive', dedupeKey: 'add-files-error' });
    } finally {
      isProcessingFolder = false;
      if (dropzone) {
        dropzone.classList.remove('is-disabled');
        dropzone.removeAttribute('aria-disabled');
      }
    }
  }

  async function handleSelectedFiles(rawFiles) {
    if (isProcessingFolder) return;
    const allFiles = Array.from(rawFiles || []);
    if (!allFiles.length) return;

    const proc = await loadOfflineProcessor().catch((err) => {
      const errMsg = `Offline processor module could not be loaded: ${err?.message || err}`;
      folderStatus.innerHTML = `<div class="gem-alert-err">${esc(errMsg)}</div>`;
      window.announceStatus?.(errMsg, { politeness: 'assertive', dedupeKey: 'add-files-error' });
      return null;
    });
    if (!proc) return;

    const found = proc.discoverDesignFiles(allFiles);
    const allSlotKeys = ['sch', 'odb', 'bom', 'netlist', 'schCcz', 'pcbCcz', 'model3d', 'model3dLib'];
    let addedCount = 0;
    for (const key of allSlotKeys) {
      if (found.files[key]) {
        stagedFiles[key] = found.files[key];
        addedCount++;
      }
    }

    // Re-classify any PDF that actually embeds a 3D U3D/PRC stream into model3d instead of sch
    if (typeof proc.is3dPdfFile === 'function') {
      for (const pf of allFiles) {
        if (pf && /\.pdf$/i.test(pf.name)) {
          try {
            if (await proc.is3dPdfFile(pf)) {
              if (stagedFiles.sch === pf) stagedFiles.sch = null;
              if (stagedFiles.model3d !== pf) {
                stagedFiles.model3d = pf;
                addedCount++;
              }
            }
          } catch (_) {}
        }
      }
    }

    // Classify any .ccz files whose filename didn't explicitly contain SCH or PCB
    if (found.cczUnknown && found.cczUnknown.length && typeof proc.classifyCczFile === 'function') {
      for (const cczFile of found.cczUnknown) {
        try {
          const role = await proc.classifyCczFile(cczFile);
          if (role === 'schCcz' || role === 'pcbCcz') {
            stagedFiles[role] = cczFile;
            addedCount++;
          }
        } catch (_) {}
      }
    }

    // Also detect Fabrication output archives/files whose filename didn't match extension heuristics
    if (!stagedFiles.odb && typeof proc.detectFabricationFormat === 'function') {
      for (const zf of allFiles) {
        if (zf && /\.(zip|xml|cvg|cad|gcd)$/i.test(zf.name) && zf !== found.files.odb) {
          try {
            if (await proc.detectFabricationFormat(zf)) {
              stagedFiles.odb = zf;
              addedCount++;
              break;
            }
          } catch (_) {}
        }
      }
    }

    // Also detect Allegro / multi-format netlists packaged as .zip or .txt
    if (!stagedFiles.netlist && typeof proc.isNetlistFile === 'function') {
      for (const nf of allFiles) {
        if (nf && /\.(zip|txt)$/i.test(nf.name) && nf !== stagedFiles.odb && nf !== found.files.odb) {
          try {
            if (await proc.isNetlistFile(nf)) {
              stagedFiles.netlist = nf;
              addedCount++;
              break;
            }
          } catch (_) {}
        }
      }
    }

    const cceWarnHtml = buildCceWarningHtml(found.cceFiles);
    const cceWarnText = buildCceWarningText(found.cceFiles);

    if (addedCount === 0) {
      if (cceWarnHtml) {
        renderStagedStatus(cceWarnHtml, { skipAnnounce: true });
        window.announceStatus?.(cceWarnText, { politeness: 'assertive', dedupeKey: 'add-files-cce-warn' });
      } else {
        renderStagedStatus(
          `<div class="gem-alert-err">No recognized design file (VisECAD <code>.ccz</code>, SCH PDF, Fabrication output file, BOM <code>.xlsx</code>, or Netlist) found in the selected/dropped file(s).</div>`,
          { skipAnnounce: true }
        );
        window.announceStatus?.(
          'No recognized design file (VisECAD .ccz, SCH PDF, Fabrication output file, BOM .xlsx, or Netlist) found in the selected or dropped files.',
          { politeness: 'assertive', dedupeKey: 'add-files-error' }
        );
      }
      return;
    }

    const summary = getStagedSummary(stagedFiles);
    if (!summary.fullReady) {
      renderStagedStatus(cceWarnHtml);
      if (cceWarnText) {
        window.announceStatus?.(cceWarnText, { politeness: 'assertive', dedupeKey: 'add-files-cce-warn' });
      }
      return;
    }

    if (cceWarnText) {
      window.announceStatus?.(cceWarnText, { politeness: 'assertive', dedupeKey: 'add-files-cce-warn' });
    }
    await processStagedFiles(summary);
  }

  if (directFilesInput) {
    directFilesInput.addEventListener('change', () => handleSelectedFiles(directFilesInput.files));
  }

  const LEGACY_FOLDER_KEY = 'sch_odb_viewer_folder_v1';
  const ENGINEERING_LS_PREFIXES = ['hw_cp_viewports_', 'xprobe_ar_align_v1_'];
  const AR_SETTINGS_LS_KEYS = [
    'xprobe_ar_camera_id_v1',
    'xprobe_ar_cfg_aruco_v1',
    'xprobe_ar_cfg_charuco_v1',
  ];
  const AR_SETTINGS_LS_PREFIXES = ['xprobe_ar_calib_v1_'];

  function clearStorageByPrefixes(storage, prefixes) {
    try {
      const toRemove = [];
      for (let i = 0; i < storage.length; i++) {
        const k = storage.key(i);
        if (k && prefixes.some((p) => k.startsWith(p))) toRemove.push(k);
      }
      toRemove.forEach((k) => storage.removeItem(k));
    } catch (_) {}
  }

  function clearOpfsDerivedData() {
    try {
      if (window.__XPROBE_PROCESSOR__?.clearLocalOpfsData) {
        return Promise.resolve(window.__XPROBE_PROCESSOR__.clearLocalOpfsData()).catch(() => {});
      }
      if (navigator.storage && typeof navigator.storage.getDirectory === 'function') {
        return navigator.storage.getDirectory()
          .then((rootDir) => (typeof rootDir.removeEntry === 'function'
            ? rootDir.removeEntry('derived', { recursive: true }).catch(() => {})
            : undefined))
          .catch(() => {});
      }
    } catch (_) {}
    return Promise.resolve();
  }

  function clearEngineeringLocalStorage() {
    try { localStorage.removeItem(LEGACY_FOLDER_KEY); } catch (_) {}
    try { sessionStorage.removeItem(LEGACY_FOLDER_KEY); } catch (_) {}
    clearStorageByPrefixes(localStorage, ENGINEERING_LS_PREFIXES);
    clearStorageByPrefixes(sessionStorage, ENGINEERING_LS_PREFIXES);
  }

  async function clearEngineeringFilesLocalData() {
    clearEngineeringLocalStorage();
    await clearOpfsDerivedData();
  }

  async function clearAllAppLocalData() {
    try { await clearOpfsDerivedData(); } catch (_) {}
    try {
      localStorage.removeItem(LEGACY_FOLDER_KEY);
      localStorage.removeItem(THEME_KEY);
      localStorage.removeItem(SHORTCUT_MODE_KEY);
      localStorage.removeItem(AUTO_UPDATE_KEY);
      AR_SETTINGS_LS_KEYS.forEach((k) => localStorage.removeItem(k));
    } catch (_) {}
    clearStorageByPrefixes(localStorage, ENGINEERING_LS_PREFIXES.concat(AR_SETTINGS_LS_PREFIXES));
    try { localStorage.clear(); } catch (_) {}
    try { sessionStorage.removeItem(LEGACY_FOLDER_KEY); } catch (_) {}
    clearStorageByPrefixes(sessionStorage, ENGINEERING_LS_PREFIXES);
    try { sessionStorage.clear(); } catch (_) {}
    try { window.__CP_API__?.clearArCalibCache?.(); } catch (_) {}
  }

  function cleanupEngineeringDataOnExit() {
    clearEngineeringLocalStorage();
    clearOpfsDerivedData();
  }
  window.addEventListener('pagehide', cleanupEngineeringDataOnExit);
  window.addEventListener('beforeunload', cleanupEngineeringDataOnExit);

  if (clearDataBtn) {
    clearDataBtn.addEventListener('click', async () => {
      try { window.__CP_API__?.stopLiveAr?.(); } catch (_) {}
      await clearAllAppLocalData();
      try {
        if ('caches' in window && window.caches && typeof window.caches.keys === 'function') {
          const keys = await window.caches.keys();
          await Promise.all(keys.map((k) => window.caches.delete(k).catch(() => false)));
        }
      } catch (_) {}
      try {
        if (navigator.serviceWorker && typeof navigator.serviceWorker.getRegistrations === 'function') {
          const regs = await navigator.serviceWorker.getRegistrations();
          await Promise.all(regs.map((r) => r.unregister().catch(() => false)));
        }
      } catch (_) {}
      applyTheme('auto', { skipPersist: true });
      applyShortcutMode('standard', { skipPersist: true });
      applyAutoUpdateChecks(true, { skipPersist: true });
      if (updateCheckStatus) updateCheckStatus.textContent = '';
      try { window.__CP_API__?.clearArSettingsState?.(); } catch (_) {}
      stagedFiles = { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null };
      setDropzoneReady(false);
      if (directFilesInput) directFilesInput.value = '';
      try { window.__CP_API__?.clearDataset?.(); } catch (_) {}
      syncViewModeAvailability(null);
      searchInput.value = '';
      renderSearchResults();
      if (folderStatus) {
        folderStatus.classList.remove('is-actionable');
      }
      const clearedSummaryHtml =
        'Cleared staged files, session design data, AR reference rasters, active Live AR camera streams, <code>localStorage</code>, <code>sessionStorage</code>, OPFS (<code>derived/</code>), Cache Storage, and registered Service Workers. On desktop builds, reset persistent storage outside the web sandbox via Windows <strong>xprobe (Reset Profile)</strong> (<code>%LOCALAPPDATA%\\xprobe\\profile</code>), Linux <code>~/.local/share/xprobe/launch.sh --reset-profile</code> (<code>~/.local/share/xprobe/profile</code>), or macOS <code>~/Applications/xprobe.app/Contents/Resources/reset-profile.sh</code> (<code>~/Library/WebKit/top.jackdojade.xprobe</code>, <code>~/Library/Caches/top.jackdojade.xprobe</code>, and <code>~/Library/HTTPStorages/top.jackdojade.xprobe</code>).';
      if (folderStatus) folderStatus.innerHTML = clearedSummaryHtml;
      if (clearDataStatus) clearDataStatus.innerHTML = clearedSummaryHtml;
      clearDataBtn.textContent = 'Local Data Cleared';
      clearTimeout(clearDataBtn._resetTimer);
      clearDataBtn._resetTimer = setTimeout(() => {
        clearDataBtn.textContent = 'Clear Local Data';
      }, 1600);
    });
  }

  // One-time legacy cleanup for removed FOLDER_KEY on every startup
  try { localStorage.removeItem(LEGACY_FOLDER_KEY); } catch (_) {}

  // Auto-open Add new files on startup when no design files are loaded
  if (!window.__CROSSPROBE_DATA__) {
    clearEngineeringFilesLocalData();
    syncViewModeAvailability(null);
    openAddFiles({ trigger: null, initialFocus: dropzone, fallbackTrigger: [addFilesBtn, topbarAddBtn, topbarMenuBtn] });
    setTimeout(() => {
      if ((!modalManager || modalManager.isTopmost(addFilesModal)) && addFilesModal && !addFilesModal.contains(document.activeElement)) {
        try { dropzone?.focus(); } catch (_) {}
      }
    }, 80);
  } else {
    const d = window.__CROSSPROBE_DATA__;
    syncViewModeAvailability(d);
    folderStatus.innerHTML = `Loaded bundled dataset <code>${esc(d.design_id || 'DESIGN')}</code>. Drop or click above to select VisECAD or Generic files for another design.`;
  }

  // ── GLOBAL SEARCH ACROSS NETS, REFDES, MPN, VALUES ───────────
  let activeResultIdx = -1;
  let currentMatches = [];
  let renderedMatchCount = 0;
  const SEARCH_RENDER_CHUNK = 150;
  const SEARCH_INPUT_DEBOUNCE_MS = 120;
  let searchDebounceTimer = null;
  let cachedSearchDataRef = null;
  let cachedSearchIndex = { items: [], compCnt: 0, netCnt: 0 };

  function cancelPendingSearchRender() {
    if (searchDebounceTimer !== null) {
      clearTimeout(searchDebounceTimer);
      searchDebounceTimer = null;
    }
  }

  function flushPendingSearchRender() {
    if (searchDebounceTimer !== null) {
      clearTimeout(searchDebounceTimer);
      searchDebounceTimer = null;
      renderSearchResults();
    }
  }

  function scheduleSearchRender() {
    const rawVal = searchInput.value || '';
    searchClear.classList.toggle('visible', rawVal.length > 0);
    cancelPendingSearchRender();
    searchDebounceTimer = setTimeout(() => {
      searchDebounceTimer = null;
      renderSearchResults();
    }, SEARCH_INPUT_DEBOUNCE_MS);
  }

  function ownProp(obj, key) {
    if (!obj || typeof obj !== 'object') return undefined;
    return Object.prototype.hasOwnProperty.call(obj, key) ? obj[key] : undefined;
  }

  function getSearchIndex() {
    const data = window.__CP_API__?.getData();
    if (!data) {
      if (cachedSearchDataRef !== null || cachedSearchIndex.items.length) {
        cachedSearchDataRef = null;
        cachedSearchIndex = { items: [], compCnt: 0, netCnt: 0 };
      }
      return cachedSearchIndex;
    }
    if (data === cachedSearchDataRef) return cachedSearchIndex;

    const items = [];
    const compMap = Object.create(null);
    (data.pcb?.components || []).forEach(c => { compMap[c.refdes] = c; });
    const bom = data.bom || {};
    const allRefs = new Set([
      ...Object.keys(compMap),
      ...Object.keys(bom),
      ...Object.keys(data.schematic?.comp_pages || {}),
      ...((data.model3d?.components || []).map((c) => c.refdes)),
    ]);

    allRefs.forEach(ref => {
      if (!ref) return;
      const c = ownProp(compMap, ref) || {};
      const b = ownProp(bom, ref) || {};
      const refStr = String(ref);
      const mpn = b.mpn || '';
      const part = c.part || '';
      const val = b.value || '';
      const mfg = b.mfg || '';
      const pkg = c.pkg || b.package || '';
      items.push({
        type: 'comp',
        id: refStr,
        refdes: refStr,
        refdesLow: refStr.toLowerCase(),
        mpn,
        mpnLow: mpn ? String(mpn).toLowerCase() : '',
        part,
        partLow: part ? String(part).toLowerCase() : '',
        value: val,
        valueLow: val ? String(val).toLowerCase() : '',
        sub: [val, mpn || part, pkg, mfg].filter(Boolean).join(' · ') || (b.desc || 'Component'),
        idRank: 0,
      });
    });
    const compCnt = items.length;

    const netSet = new Set();
    (data.pcb?.nets || []).forEach(n => { if (n && n !== '$NONE$') netSet.add(n); });
    Object.keys(data.edif_nets || {}).forEach(n => { if (n && n !== '$NONE$') netSet.add(n); });
    Object.keys(data.schematic?.net_pages || {}).forEach(n => { if (n && n !== '$NONE$') netSet.add(n); });
    netSet.forEach(net => {
      const netStr = String(net);
      const pins = ownProp(data.edif_nets, net) || [];
      items.push({
        type: 'net',
        id: netStr,
        net: netStr,
        netLow: netStr.toLowerCase(),
        sub: pins.length ? `${pins.length} pins (${pins.slice(0, 4).join(', ')}${pins.length > 4 ? '…' : ''})` : 'PCB / Schematic Net',
        idRank: 0,
      });
    });
    const netCnt = items.length - compCnt;

    const sortedById = items.slice().sort((a, b) => a.id.localeCompare(b.id));
    for (let i = 0; i < sortedById.length; i++) {
      sortedById[i].idRank = i;
    }

    cachedSearchDataRef = data;
    cachedSearchIndex = { items, compCnt, netCnt };
    return cachedSearchIndex;
  }

  function buildSearchItems() {
    return getSearchIndex().items;
  }

  function scoreMatch(item, q) {
    if (item.type === 'net') {
      const nl = item.netLow;
      if (nl === q) return { score: 1, field: 'Net' };
      if (nl.startsWith(q)) return { score: 4, field: 'Net' };
      if (nl.includes(q)) return { score: 8, field: 'Net' };
      return null;
    }
    let bestScore = 99;
    let bestField = null;

    const r = item.refdesLow;
    if (r) {
      if (r === q) return { score: 0, field: 'RefDes' };
      if (r.startsWith(q)) { bestScore = 4; bestField = 'RefDes'; }
      else if (r.includes(q)) { bestScore = 8; bestField = 'RefDes'; }
    }

    const m = item.mpnLow;
    if (m) {
      let s = 99;
      if (m === q) s = 2;
      else if (m.startsWith(q)) s = 6;
      else if (m.includes(q)) s = 10;
      if (s < bestScore) { bestScore = s; bestField = 'MPN'; }
    }

    const p = item.partLow;
    if (p) {
      let s = 99;
      if (p === q) s = 2;
      else if (p.startsWith(q)) s = 6;
      else if (p.includes(q)) s = 10;
      if (s < bestScore) { bestScore = s; bestField = 'Part'; }
    }

    const v = item.valueLow;
    if (v) {
      let s = 99;
      if (v === q) s = 3;
      else if (v.startsWith(q)) s = 7;
      else if (v.includes(q)) s = 11;
      if (s < bestScore) { bestScore = s; bestField = 'Value'; }
    }

    return bestField !== null ? { score: bestScore, field: bestField } : null;
  }

  function selectMatch(m, opts = {}) {
    if (!m || !window.__CP_API__) return;
    window.__CP_API__.selectEntity(m.type, m.id, { multi: !!opts.multi, jumpSchPage: true });
    const caps = window.__CP_API__.getCapabilities?.();
    if (caps && !caps.hasSch && caps.hasPcb) {
      window.__CP_API__.setPcbTab?.('props');
    }
    window.__CP_API__.focusSelectionOnPcb();
    window.__CP_API__.focusSelectionOnSch();
  }

  function isMatchSelected(m) {
    const sel = window.__CP_API__?.getSelection?.() || [];
    return sel.some(s => s.type === m.type && s.id === m.id);
  }

  function syncSearchActiveDescendant() {
    if (!searchInput) return;
    const isOpen = Boolean(searchModal && searchModal.classList.contains('open'));
    if (!isOpen || searchResults.hidden || activeResultIdx < 0 || activeResultIdx >= currentMatches.length) {
      searchInput.removeAttribute('aria-activedescendant');
      return;
    }
    const optId = `gem-search-opt-${activeResultIdx}`;
    if (document.getElementById(optId)) {
      searchInput.setAttribute('aria-activedescendant', optId);
    } else {
      searchInput.removeAttribute('aria-activedescendant');
    }
  }

  function syncSearchActiveOption(prevIdx, scrollIntoView = false) {
    if (prevIdx !== activeResultIdx && prevIdx >= 0) {
      const prevEl = document.getElementById(`gem-search-opt-${prevIdx}`);
      if (prevEl) {
        prevEl.classList.remove('active');
        prevEl.setAttribute('aria-selected', 'false');
      }
    }
    if (activeResultIdx >= 0) {
      const nextEl = document.getElementById(`gem-search-opt-${activeResultIdx}`);
      if (nextEl) {
        nextEl.classList.add('active');
        nextEl.setAttribute('aria-selected', 'true');
        if (scrollIntoView) nextEl.scrollIntoView({ block: 'nearest' });
      }
    }
    syncSearchActiveDescendant();
  }

  function syncSearchSelectionHighlight() {
    searchResults.querySelectorAll('[data-sr-idx]').forEach(el => {
      const idx = Number(el.dataset.srIdx);
      const m = currentMatches[idx];
      const on = m ? isMatchSelected(m) : false;
      el.classList.toggle('active', on);
      el.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    syncSearchActiveDescendant();
  }

  function appendSearchChunk() {
    if (renderedMatchCount >= currentMatches.length) return;
    const end = Math.min(renderedMatchCount + SEARCH_RENDER_CHUNK, currentMatches.length);
    const fragHtml = [];
    for (let i = renderedMatchCount; i < end; i++) {
      fragHtml.push(renderResultHtml(currentMatches[i], i));
    }
    searchResults.insertAdjacentHTML('beforeend', fragHtml.join(''));
    renderedMatchCount = end;
  }

  function renderSearchResults() {
    cancelPendingSearchRender();
    const rawVal = searchInput.value || '';
    const q = rawVal.trim().toLowerCase();
    searchClear.classList.toggle('visible', rawVal.length > 0);
    const { items: allItems, compCnt, netCnt } = getSearchIndex();
    const isOpen = Boolean(searchModal && searchModal.classList.contains('open'));
    renderedMatchCount = 0;
    searchResults.scrollTop = 0;

    if (!q) {
      currentMatches = allItems.map(it => ({
        ...it,
        field: it.type === 'net' ? 'Net' : 'RefDes',
      }));
      activeResultIdx = -1;
      if (!currentMatches.length) {
        if (searchSectionLbl) {
          searchSectionLbl.textContent = '';
          searchSectionLbl.hidden = true;
        }
        if (searchStatus) {
          searchStatus.textContent = 'No items loaded. Open Add new files to load design files.';
        }
        searchResults.innerHTML = '';
        searchResults.hidden = true;
        searchInput.setAttribute('aria-expanded', 'false');
        searchInput.removeAttribute('aria-activedescendant');
        return;
      }
      if (searchStatus) searchStatus.textContent = '';
      if (searchSectionLbl) {
        searchSectionLbl.textContent = `All items (${compCnt} components, ${netCnt} nets)`;
        searchSectionLbl.hidden = false;
      }
      searchResults.innerHTML = '';
      searchResults.hidden = false;
      appendSearchChunk();
      searchInput.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      syncSearchActiveDescendant();
      return;
    }

    const hits = [];
    for (const it of allItems) {
      const m = scoreMatch(it, q);
      if (m) hits.push({ ...it, score: m.score, field: m.field });
    }
    hits.sort((a, b) => (a.score - b.score) || (a.idRank - b.idRank));
    currentMatches = hits;
    activeResultIdx = currentMatches.length ? 0 : -1;

    if (searchSectionLbl) {
      searchSectionLbl.textContent = '';
      searchSectionLbl.hidden = true;
    }

    if (!currentMatches.length) {
      if (searchStatus) searchStatus.textContent = 'No results found';
      searchResults.innerHTML = '';
      searchResults.hidden = true;
      searchInput.setAttribute('aria-expanded', 'false');
      searchInput.removeAttribute('aria-activedescendant');
      return;
    }
    if (searchStatus) searchStatus.textContent = '';
    searchResults.innerHTML = '';
    searchResults.hidden = false;
    appendSearchChunk();
    searchInput.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    syncSearchActiveDescendant();
  }

  function renderResultHtml(m, idx) {
    const typeCls = m.type === 'comp' ? 'gem-badge-comp' : 'gem-badge-net';
    const typeTxt = m.type === 'comp' ? 'COMP' : 'NET';
    const isSel = isMatchSelected(m) || (activeResultIdx >= 0 && idx === activeResultIdx && !(window.__CP_API__?.getSelection?.() || []).length);
    const actCls = isSel ? ' active' : '';
    return `
      <button type="button" id="gem-search-opt-${idx}" class="gem-search-item${actCls}" data-sr-idx="${idx}" role="option" aria-selected="${isSel ? 'true' : 'false'}">
        <div class="gem-search-item-top">
          <span class="gem-search-id">${esc(m.id)}</span>
          <span class="gem-search-pills">
            <span class="gem-badge gem-badge-field">${esc(m.field)}</span>
            <span class="gem-badge ${typeCls}">${typeTxt}</span>
          </span>
        </div>
        <div class="gem-search-sub">${esc(m.sub)}</div>
      </button>`;
  }

  searchResults.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-sr-idx]');
    if (!btn) return;
    const idx = Number(btn.dataset.srIdx);
    activeResultIdx = idx;
    selectMatch(currentMatches[idx], { multi: !!e.shiftKey });
    syncSearchSelectionHighlight();
    if (!e.shiftKey) closeSearch();
  });

  searchResults.addEventListener('scroll', () => {
    if (renderedMatchCount >= currentMatches.length) return;
    if (searchResults.scrollTop + searchResults.clientHeight >= searchResults.scrollHeight - 240) {
      appendSearchChunk();
    }
  });

  searchInput.addEventListener('input', scheduleSearchRender);
  searchClear.addEventListener('click', () => {
    cancelPendingSearchRender();
    searchInput.value = '';
    renderSearchResults();
    searchInput.focus();
  });
  searchInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      flushPendingSearchRender();
      if (activeResultIdx >= 0 && activeResultIdx < currentMatches.length) {
        e.preventDefault();
        selectMatch(currentMatches[activeResultIdx]);
        closeSearch();
      }
      return;
    }
    if (!currentMatches.length) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      const prevIdx = activeResultIdx;
      activeResultIdx = (activeResultIdx + 1) % currentMatches.length;
      while (renderedMatchCount <= activeResultIdx && renderedMatchCount < currentMatches.length) {
        appendSearchChunk();
      }
      syncSearchActiveOption(prevIdx, true);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      const prevIdx = activeResultIdx;
      if (activeResultIdx <= 0) {
        activeResultIdx = renderedMatchCount >= currentMatches.length ? currentMatches.length - 1 : 0;
      } else {
        activeResultIdx = activeResultIdx - 1;
      }
      syncSearchActiveOption(prevIdx, true);
    }
  });
})();
"""
