from unreal import AssetToolsHelpers, AssetImportTask, FbxImportUI, StaticMesh, Texture2D, EditorAssetLibrary, StaticMaterial, StringLibrary, Material, MaterialEditingLibrary, MaterialExpressionTextureSampleParameter2D as TextureSample2D, MaterialProperty, MaterialFactoryNew, MaterialInstanceConstant,MaterialInstanceConstantFactoryNew,TextureParameterValue,MaterialParameterInfo
#Send over textures from substance and build materials properly in UE with only 1 click
#Importing directory path from computer's Path database to "guide" the script on where to search
from pathlib import Path
print("hello from vscode!") #Testing code to confirm python is functioning in UE environment, just prints out "hello from vscode!"
#Defines class containing the functions and variables of function, compressed into class for organization and Quality of Life purposes.
class UnrealUtilities:
    def __init__(self): #Initializes the class, allowing it to "exist" and by extension enables the rest of the functions to work.
        self.substanceRootDir = "/Game/Substance/" #Defines the script's main Substance directory inside Content Drawer and a new folder called Substance
        self.substanceTempDir = self.substanceRootDir + "temp" #Takes the existing root directory for the main Substance folder and adds a temporary folder to it

        self.baseColorName = "BaseColor"
        self.normalName = "Normal"
        self.occRoughnessMetallicName = "OcclusionRoughnessMetallic"

        self.baseMaterialName = "M_SubstanceBase"

        self.baseMaterialPath = self.substanceRootDir + self.baseMaterialName

    #Creates a function called LoadMeshFromPath with two parameters for itself, and for the mesh object's path. Creates a parameter defined for mesh object file location to be used inside function that serves as an input plug for other functions/code
    def LoadMeshFromPath(self, meshPath):#creates params to use any variables inside function and input a file directory that it'll use to find meshes
        meshName = Path(meshPath).stem #Defines meshName variable by setting it to be the meshPath directory obtained from searching inside of the Path directory library inside computer, tells script where object is.
        print(f"mesh name is: {meshName}") #Debug prints what object the script just grabbed
        importTask = AssetImportTask() #Calls Unreal's import job class and sets it equal to importTask to make it easier to call in script.

        importTask.replace_existing = True        #Tells Unreal to replace the object inside content drawer if it already exists
        importTask.filename = str(meshPath)        #Tells Unreal what file to import by giving it the predefined file path created earlier.
        importTask.destination_path = "/Game/" + meshName   #Tells Unreal where to place the imported file and what to name it
        importTask.automated = True     #Tells Unreal to be obedient and follow orders without question(import assets w/ given data won't ask user questions/show error messages)
        importTask.save = True  #Tells Unreal to save the asset, preventing that annoying "*" from showing up on every single asset.

        fbxImportOptions = FbxImportUI()    #Calls FbxImportUI class and sets it equal to a variable to make it easier to call.
        fbxImportOptions.import_mesh = True #Tells Unreal to import polygons, allows geometry to import properly
        fbxImportOptions.import_as_skeletal = False #Tells Unreal to not import as rig/skeleton, only imports Geometry
        fbxImportOptions.import_materials = False   #Tells Unreal not to import any materials attached to imported model
        fbxImportOptions.static_mesh_import_data.combine_meshes = True  #Tells Unreal to combine meshes together if fbx has multiple, prevents any separate parts from importing as their own model(useful for characters or multipart objects)

        importTask.options = fbxImportOptions   #Grabs the defined options above and sends them over as instructions to the import job so it knows what to do.

        AssetToolsHelpers.get_asset_tools().import_asset_tasks([importTask]) #Uses Unreal's AssetToolsHelpers class and feeds it our settings to finally import our mesh
        imported = importTask.get_objects()[0] #Defines what was imported after the job is complete by telling it to grab the first item of the list of imported objects(should only be 1)
        print(imported) #Debug prints to confirm what we imported
        return imported #Returns what we imported so it can be accessed by other functions

#Similar to mesh import but for textures instead
    def LoadTextureFromPath(self, texturePath):#Creates function and with itself and texturePath as valid input parameters, allows us to call on any variables stored inside function, and input a file directory that it'll use to find textures
        importTask = AssetImportTask() #Calls FbxImportUI class and sets it equal to a variable to make it easier to call.
        importTask.replace_existing = True #Tells Unreal to replace the object inside content drawer if it already exists
        importTask.filename = str(texturePath) #Tells Unreal what file to import by giving it the predefined file path created earlier as a string.
        importTask.destination_path = self.substanceTempDir #Tells Unreal where to place the imported
        importTask.automated = True #Tells Unreal to import assets with given data won't ask user questions/show error messages
        importTask.save = True #Tells Unreal to save the asset, preventing the "*" warning popup

        AssetToolsHelpers.get_asset_tools().import_asset_tasks([importTask]) #Tells AssetToolsHelpers what to do when importing
        imported = importTask.get_objects()[0] #Defines what was imported after the job is complete by telling it to grab the first item of the list of imported objects(should only be 1)
        print(imported) #Debug prints to confirm what we imported
        return imported #Returns what we imported so it can be accessed by other functions

    def ImportFromDir(self, dir):#Creates function for script to browse through computer w self and dir parameters, so that it can use internal variables, and so that it can have a file location/directory plugged into it.
        meshes = [] #Creates a list called meshes, to tell script all meshes to import
        textures = [] #Creates a list called textures to tell script all textures to import.

        for path in Path(dir).iterdir(): #for loop, tells loop to run for every filepath inside the given repository/folder to search in
            if ".fbx" in str(path).lower(): #Tells script that if it finds any form of .fbx to reduce it to lowercase, safeproofs script against any .FBX files
                meshes.append(self.LoadMeshFromPath(path)) #tells script to append any valid targets it finds to meshes list and sends list over to LoadMeshFromPath to execute script and import meshes
            else:#Anything it finds that isn't a .fbx will then ---->
                textures.append(self.LoadTextureFromPath(path))#be appended/added to the textures list and be sent over to LoadTextureFromPath to be imported as a texture(possible downside to this is that this script only works if the only mesh files are fbx, obj or other formats might break it)

        for mesh in meshes: #For every mesh in the meshes list, send over to Build Materials alongside the textures list.
            self.BuildMaterialForMesh(mesh, textures)#Sends every mesh inside of meshes to create a material alongside the textures list.

    
    def BuildMaterialForMesh(self, mesh: StaticMesh, textures: list[Texture2D]):#Creates function w 3 variables and hard defines mesh as a StaticMesh and textures as a list containing Texture2d objects
        meshName = mesh.get_name() #Defines variable meshName by grabbing the name of every fbx fed into it through the mesh variable
        materialDir = f"/Game/{meshName}/Materials/" #Tells script where to place materials by creating a new directory and subdirectory called Material for every unique mesh name
        EditorAssetLibrary.delete_directory(materialDir) # remove the old materials so we can rebuild the new ones
        for i, materialElement in enumerate(mesh.static_materials):#For every material element inside the mesh(list of meshes)(looking through a list of static_materials) that the script is given, takes the existing unique default material assigned to every mesh and replaces it with the new created material sharing the same name as the mesh it's connected to
            materialElement: StaticMaterial = materialElement #Forcefully replaces existing material with new material by overriding the old material
            print(f"found material: {materialElement.material_slot_name} at index: {i}") #Confirms what we found a material at a certain index in the textures list. Prints out slot name to differentiate materials on console
            baseColor, normal, occRoughnessMetalic = self.GetTexturesForMaterial(mesh.get_name(), materialElement, textures)
            print(f"textures are:")
            print(baseColor)
            print(normal)
            print(occRoughnessMetalic)
            baseMat = self.BuildBaseMaterial()
            print(f"made base material: {baseMat}")

            materialName= StringLibrary.conv_name_to_string(materialElement.material_slot_name)#turns mat name into str to use
            materialInstName = "MInst_" + materialName
            materialInst: MaterialInstanceConstant = AssetToolsHelpers.get_asset_tools().create_asset(
                asset_name=materialInstName,
                package_path=materialDir + materialName,
                asset_class=MaterialInstanceConstant,
                factory=MaterialInstanceConstantFactoryNew()
            )

            materialInst.set_editor_property("parent", baseMat)
            baseColorTextureParam = TextureParameterValue(MaterialParameterInfo(self.baseColorName), baseColor) #Defining parameter of material(name, value)
            normalTextureParam = TextureParameterValue(MaterialParameterInfo(self.normalName), normal)
            occRoughnessMetalicParam = TextureParameterValue(MaterialParameterInfo(self.occRoughnessMetallicName), occRoughnessMetalic)

            materialInst.set_editor_property("texture_parameter_values", [baseColorTextureParam, normalTextureParam, occRoughnessMetalicParam])

            mesh.set_material(i, materialInst)#assigns every instance material to model, order shouldn't matter bc of textures

            EditorAssetLibrary.rename_asset(baseColor.get_path_name(), f"{materialDir}{materialName}/{baseColor.get_name()}")
            EditorAssetLibrary.rename_asset(normal.get_path_name(), f"{materialDir}{materialName}/{normal.get_name()}")
            EditorAssetLibrary.rename_asset(occRoughnessMetalic.get_path_name(), f"{materialDir}{materialName}/{occRoughnessMetalic.get_name()}")

            EditorAssetLibrary.save_asset(materialInst.get_path_name())

        EditorAssetLibrary.save_asset(mesh.get_path_name())  

    def GetTexturesForMaterial(self, meshName: str,  materialElement: StaticMaterial, textures: list[Texture2D]):
        materialElement: StaticMaterial = materialElement
        materialSlotNameStr = StringLibrary.conv_name_to_string(materialElement.material_slot_name)

        baseColor = None
        normal = None
        occRoughnessMetallic = None

        for texture in textures:
            #is this texture for the mesh
            if meshName not in texture.get_name():
                continue

            #is this texture for the material
            if materialSlotNameStr not in texture.get_name():
                continue

            if self.baseColorName in texture.get_name():
                baseColor = texture
            
            if self.normalName in texture.get_name():
                normal = texture
            
            if self.occRoughnessMetallicName in texture.get_name():
                occRoughnessMetallic = texture

        return baseColor, normal, occRoughnessMetallic
    def BuildBaseMaterial(self):
        if EditorAssetLibrary.does_asset_exist(self.baseMaterialPath):
            EditorAssetLibrary.delete_asset(self.baseMaterialPath)

        #Makes material with name self.baseMaterialName, at self.substanceRootDir, then using the MaterialFactory() as the maker (which creates a brand new material)
        baseMat = AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name=self.baseMaterialName,
            package_path=self.substanceRootDir,
            asset_class=Material,
            factory=MaterialFactoryNew() 
        )

        baseColor = MaterialEditingLibrary.create_material_expression(baseMat, TextureSample2D, -800,0)#Makes node
        baseColor.set_editor_property("parameter_name", self.baseColorName)
        MaterialEditingLibrary.connect_material_property(baseColor, "RGB", MaterialProperty.MP_BASE_COLOR) #Connects node to material property on material (Node, Output channel, Material property to connect to)

        normal = MaterialEditingLibrary.create_material_expression(baseMat, TextureSample2D, -800, 400)
        normal.set_editor_property("parameter_name", self.normalName)
        normal.set_editor_property("texture", EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")) #Forces it to run as normal
        MaterialEditingLibrary.connect_material_property(normal,"RGB", MaterialProperty.MP_NORMAL)

        occRoughnessMetallic = MaterialEditingLibrary.create_material_expression(baseMat, TextureSample2D, -800, 800)
        occRoughnessMetallic.set_editor_property("parameter_name", self.occRoughnessMetallicName)
        MaterialEditingLibrary.connect_material_property(occRoughnessMetallic, "R", MaterialProperty.MP_AMBIENT_OCCLUSION)
        MaterialEditingLibrary.connect_material_property(occRoughnessMetallic, "G", MaterialProperty.MP_ROUGHNESS)
        MaterialEditingLibrary.connect_material_property(occRoughnessMetallic, "B", MaterialProperty.MP_METALLIC)

        EditorAssetLibrary.save_asset(baseMat.get_path_name()) #Tells engine to save asset because assets don't save automatically
        return baseMat

# UnrealUtilities().ImportFromDir("D:/Assets/Tiffa/")