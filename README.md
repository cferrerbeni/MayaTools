# My Python Plugins

An omni-repository of python plugins built for various 3d software programs. 

---

* __Limb Rigger__ 
  
        Rigging tool to automatically construct and rig the arm/leg with given joints
    
* __Substance to Unreal__
        
        Send Model and Texture from Substance Painter to Unreal Engine
  
---------------
## Tech Stack

|Name  |Version |
|------|--------|
|Python| 3.11.9 |
|Poetry| 2.2.1  |
|PySide| 6      |

----

## Limb Rigger
<img src="./documentation/documentationAssets/mayaLimbRigger.png" width=300>

### How To Install:
1. Copy ```src/LimbRigger.py``` to the ```Documents/Maya/Scripts/``` folder.
   
2. Reopen maya, on any shelf, click on the gear button, and click ```Edit Shelf```, in the edit shelf popup window, add a new shelf button, and name it Limb Rigger:

<img src="./documentation/documentationAssets/Install LimbRigger 1-2.png">

3. Go to the command tab of the edit shelf window, and add the following python command:
```py
from LimbRigger import Run
Run()
```

<img src="./documentation/documentationAssets/Install LimbRigger 2-2.png">

### How To Use:
1. Select the 3 joints you need to rig and click on ```Set Joints```

2. Use the ```Controller Size``` slider to adjust controller size

3. Set Controller color with ```Color Override RGB``` sliders
   
4. Click on the ```Rig Limb``` button.

---

## Substance To Unreal

### How To Install
1. Copy ```src/substance/_to_unreal/modules``` and ```src/substance/_to_unreal/plugins``` to the ```Documents/Adobe/Adobe Substance 3d Painter/python``` folder.

1. Restart Substance Painter and the plugin should appear under: ```File/Send To Unreal Engine```

   * To allow importing to Unreal Engine, go to the project settings of your Unreal Engine project, check on ```Remote Execution``` under the ```Plugins - Python``` tab. 

        <img src="./documentation/documentationAssets/EnableRemoteExecutionUE.png">

### How To Use

Simply click on  ```File/Send To Unreal Engine``` and the model & textures should be automatically sent to your Unreal Engine project, and the material should be automatically built and assigned.

<img src="./documentation/documentationAssets/Substance Install Result.png">