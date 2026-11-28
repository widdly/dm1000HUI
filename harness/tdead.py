exec(open("harness/tcustom.py").read().split('# PLAY toggle')[0])
class Dead(object):          # a parameter of a device that no longer exists
    @property
    def name(s): raise RuntimeError("Python argument types in None.None(DeviceParameter) did not match C++ signature")
    @property
    def value(s): raise RuntimeError("dead")
    min=0.0; max=1.0; is_quantized=False; is_enabled=True
    def str_for_value(s, v): raise RuntimeError("dead")
u0._set_mode(10); tick(3)
SH.dev_params=[Dead() for i in range(8)]
try:
    u0._send_names(); u0._update_lcd(); tick(5); print("dead parameters: no crash | dev_params now", len(SH.dev_params))
except Exception as e:
    print("CRASH", e)
tick(5); print("after next poll: device", SH.dev and SH.dev.name, "| params", len(SH.dev_params))
# new Set: first instance forgets everything that points into the old Set
SH.selected=[object()]; SH.patch_last=object(); SH.browse={"x":1}
u0._forget_set(); print("forget_set -> dev", SH.dev, "selected", SH.selected, "browse", SH.browse)
