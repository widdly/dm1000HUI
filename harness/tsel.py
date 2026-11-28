exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
import Live as L
vis={"Detail/Clip":True}
class AV:
    def is_view_visible(self,n): return vis.get(n,False)
    def show_view(self,n):
        for k in list(vis): 
            if k.startswith("Detail/"): vis[k]=False
        vis[n]=True
import types as _t; L.Application=_t.SimpleNamespace(get_application=lambda: type("A",(),{"view":AV()})())
def selp(z,inst=u0): k(z,1,True,inst); tick(1); k(z,1,False,inst); tick(2)
Clock.t+=1; selp(3); print("SEL 4 (not selected) -> selected", SONG.view.selected_track.name, "| clip view", vis.get("Detail/Clip"))
Clock.t+=1; selp(3); print("SEL 4 again -> clip", vis.get("Detail/Clip"), "device", vis.get("Detail/DeviceChain"))
Clock.t+=1; selp(3); print("SEL 4 again -> clip", vis.get("Detail/Clip"), "device", vis.get("Detail/DeviceChain"))
Clock.t+=1; selp(5); print("SEL 6 -> selected", SONG.view.selected_track.name, "clip", vis.get("Detail/Clip"))
