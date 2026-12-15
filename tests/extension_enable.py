import bpy,sys,traceback
mod=sys.argv[-1]
try:
 bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.'+mod)
 print('ENABLED',mod)
except Exception:
 traceback.print_exc()
 raise
