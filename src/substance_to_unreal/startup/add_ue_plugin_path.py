import importlib
import substance_painter_plugins

def start_plugin():
    print("automatically called here")
    substance_painter_plugins.path.append("D:/ProfileRedirect/ferrerbe/Downloads/MayaTools/src/substance_to_unreal")
    print(substance_painter_plugins.path)
    substance_painter_plugins.update_sys_path()
def close_plugin():
    print("automatically closed plugin")