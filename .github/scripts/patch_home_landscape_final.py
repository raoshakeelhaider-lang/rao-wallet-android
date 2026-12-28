from pathlib import Path
import sys
p = Path(sys.argv[1]) / "style.css"
s = p.read_text(encoding="utf-8")
marker = "/* Rao v6: last-in-cascade landscape Home viewport grid. */"
if marker not in s:
    s += """
/* Rao v6: last-in-cascade landscape Home viewport grid. */
@media (max-height:500px) and (min-width:361px) and (max-width:1000px) {
 #wallet-view:not(.hidden){position:fixed!important;top:46px!important;bottom:54px!important;left:10px!important;right:10px!important;width:auto!important;height:auto!important;min-height:0!important;max-height:none!important;margin:0!important;padding:0!important;overflow:hidden!important;box-sizing:border-box!important;display:block!important}
 #wallet-view>#home-page:not(.hidden){position:absolute!important;inset:0!important;display:grid!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:40px 19px minmax(0,1fr) 36px!important;grid-auto-rows:0!important;gap:0!important;width:100%!important;height:100%!important;min-height:0!important;max-height:100%!important;margin:0!important;padding:0!important;overflow:hidden!important;align-content:stretch!important;box-sizing:border-box!important}
 #wallet-view>#home-page:not(.hidden)>.profile-hero{position:relative!important;inset:auto!important;grid-column:1!important;grid-row:1!important;display:flex!important;flex:none!important;width:100%!important;height:40px!important;min-height:40px!important;max-height:40px!important;margin:0!important;padding:1px 4px!important;overflow:hidden!important;box-sizing:border-box!important}
 #wallet-view>#home-page:not(.hidden)>.section-title{position:relative!important;inset:auto!important;grid-column:1!important;grid-row:2!important;display:flex!important;align-items:center!important;width:100%!important;height:19px!important;min-height:19px!important;max-height:19px!important;margin:0!important;padding:0!important;overflow:hidden!important}
 #wallet-view>#home-page:not(.hidden)>.folder-grid{position:relative!important;inset:auto!important;grid-column:1!important;grid-row:3!important;display:grid!important;align-self:stretch!important;width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;max-height:none!important;margin:0!important;padding:0!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;grid-template-rows:repeat(2,minmax(0,1fr))!important;grid-auto-flow:row!important;gap:3px!important;overflow:hidden!important;box-sizing:border-box!important}
 #wallet-view>#home-page:not(.hidden)>.folder-grid>.folder-card{position:relative!important;inset:auto!important;display:flex!important;flex-direction:column!important;align-items:flex-start!important;justify-content:center!important;width:100%!important;height:100%!important;min-width:0!important;min-height:0!important;max-height:none!important;margin:0!important;padding:2px 5px!important;transform:none!important;float:none!important;overflow:hidden!important}
 #wallet-view>#home-page:not(.hidden)>.home-lower{display:none!important}
 #wallet-view>#home-page:not(.hidden)>.storage-strip{position:relative!important;inset:auto!important;grid-column:1!important;grid-row:4!important;display:flex!important;align-self:stretch!important;width:100%!important;height:36px!important;min-height:36px!important;max-height:36px!important;margin:0!important;padding:3px 5px!important;gap:5px!important;transform:none!important;overflow:hidden!important;box-sizing:border-box!important}
 #wallet-view>#home-page:not(.hidden) .storage-ring{width:27px!important;height:27px!important;flex:0 0 27px!important}
 #wallet-view>#home-page:not(.hidden) .storage-ring span,#wallet-view>#home-page:not(.hidden) .storage-line,#wallet-view>#home-page:not(.hidden) .storage-line span{font-size:6px!important}
 #wallet-view>#home-page:not(.hidden) .storage-info small,#wallet-view>#home-page:not(.hidden) .upgrade-link{font-size:5px!important}
}
"""
    p.write_text(s, encoding="utf-8")
print("LANDSCAPE HOME V6 APPLIED")
