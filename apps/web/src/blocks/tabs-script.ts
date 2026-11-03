/**
 * Upgrades server-rendered sections into WAI-ARIA tabs (research R10). An inline script, not a
 * client component: client components in CMS blocks land in the home page bundle (002 R16).
 *
 * Markup: a container `#id` with a `[data-tablist]` (hidden until this runs) of `button[data-tab=panelId]`
 * and panels `#panelId[data-tab-panel]`. Without JS every panel stays visible, one after another.
 * Elements marked `[data-tab-title]` (panel headings for the no-JS view) are hidden once upgraded.
 * Inactive panels get `[data-inactive]` (hidden by globals.css). A tab bar that isn't displayed (e.g. the
 * reader's mobile-only tabs on desktop) is left alone; `.tabs-mobile-only` re-shows panels on wide screens.
 */
export function tabsScript(containerId: string): string {
  const id = JSON.stringify(containerId);
  return `(function(){var c=document.getElementById(${id});if(!c||c.dataset.ready)return;c.dataset.ready="1";var l=c.querySelector("[data-tablist]");if(!l)return;var t=[].slice.call(l.querySelectorAll("[data-tab]"));if(!t.length)return;l.hidden=false;if(getComputedStyle(l).display==="none"){l.hidden=true;delete c.dataset.ready;return}l.setAttribute("role","tablist");c.querySelectorAll("[data-tab-title]").forEach(function(h){h.hidden=true});function s(i,f){t.forEach(function(b,j){var p=document.getElementById(b.dataset.tab);var on=i===j;b.setAttribute("aria-selected",on?"true":"false");b.tabIndex=on?0:-1;if(p){on?p.removeAttribute("data-inactive"):p.setAttribute("data-inactive","")}});if(f)t[i].focus()}t.forEach(function(b,i){b.setAttribute("role","tab");b.id=b.id||b.dataset.tab+"-tab";b.setAttribute("aria-controls",b.dataset.tab);var p=document.getElementById(b.dataset.tab);if(p){p.setAttribute("role","tabpanel");p.setAttribute("aria-labelledby",b.id);p.tabIndex=0}b.addEventListener("click",function(){s(i,false)});b.addEventListener("keydown",function(e){var k=e.key,n=null;if(k==="ArrowRight")n=(i+1)%t.length;else if(k==="ArrowLeft")n=(i-1+t.length)%t.length;else if(k==="Home")n=0;else if(k==="End")n=t.length-1;if(n!==null){e.preventDefault();s(n,true)}})});s(0,false)})()`;
}

/** A block id made safe for HTML ids and ARIA references (letters, digits, `-`, `_`). */
export function domId(id: string): string {
  return id.replace(/[^\w-]/g, "-");
}
