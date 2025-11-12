from pathlib import Path  # Used to handle filesystem paths in a clean, platform-independent way (e.g., joining folders, getting parent directories)
import os  # Provides functions for interacting with the operating system, like checking and creating directories
import substance_painter  # Gives access to Substance Painter's Python API, used for project and texture operations
from PySide6.QtGui import QAction  # Used to create custom menu actions within Substance Painter’s user interface
import shutil  # Used for high-level file operations, like deleting or copying entire folders
import remote_execution  # Enables communication and command execution between Substance Painter and Unreal Engine
import threading  # Allows running tasks in parallel threads so the UI doesn’t freeze during long operations


def SendToUnrealEngine():
    # Get the path to the currently open Substance Painter project file.
    # We need this to know where the project and its related files are stored.
    filePath = Path(substance_painter.project.file_path())

    # Define the export directory as a folder next to the project file.
    # This keeps exports organized in the same location as the Substance project.
    exportDir = str(filePath.parent / substance_painter.project.name())

    # If the export directory already exists, remove it entirely before exporting again.
    # This ensures we always export a fresh, up-to-date set of textures and meshes.
    if os.path.exists(exportDir):
        shutil.rmtree(exportDir)

    # Create the export directory so Substance Painter has a valid location to write to.
    # 'exist_ok=True' prevents errors if the folder somehow already exists.
    os.makedirs(exportDir, exist_ok=True)
    print(f"exporting to: {exportDir}")

    # Retrieve all texture sets from the current project.
    # Each texture set represents a material group that needs to be exported.
    textureSets = substance_painter.textureset.all_texture_sets()
    exportList = []

    # Build a list of export targets based on all texture sets in the project.
    # This tells Substance Painter which texture sets to export.
    for textureSet in textureSets:
        exportList.append({"rootPath": str(textureSet)})

    # Print the export list for debugging purposes, confirming what will be exported.
    print(exportList)

    # Define which export preset to use — in this case, the "Unreal Engine (Packed)" preset.
    # This preset ensures exported textures match Unreal’s expected PBR texture packing format.
    exportPreset = substance_painter.resource.ResourceID(
        context="starter_assets",
        name="Unreal Engine (Packed)"
    )

    # Create the configuration dictionary that tells Substance Painter how to export textures.
    # Includes format, bit depth, dithering, and the preset to use.
    exportConfig = {
        "exportShaderParams": False,  # Avoid exporting unnecessary shader parameters, keeping exports clean
        "exportPath": exportDir,  # Destination folder for exported files
        "defaultExportPreset": exportPreset.url(),  # Use the Unreal Engine export preset
        "exportList": exportList,  # Specify which texture sets to export
        "exportParameters":  # Additional texture export options for file format and quality
        [
            {
                "parameters":
                {
                    "fileFormat": "tga",  # Unreal-friendly texture format with alpha support
                    "bitDepth": "8",  # 8-bit textures are standard for game assets
                    "dithering": True,  # Helps smooth out gradients and reduce color banding
                    "paddingAlgorithm": "infinite"  # Extends edge pixels infinitely to prevent seams in UV borders
                }
            }
        ]
    }

    # Execute the export process using the defined configuration.
    # This step actually writes all textures to the export folder.
    substance_painter.export.export_project_textures(exportConfig)

    # Create a name for the mesh file that matches the project name, adding the .fbx extension.
    # Unreal uses FBX for importing meshes, so we export it in that format.
    meshName = substance_painter.project.name() + ".fbx"

    # Define the full path to where the mesh file will be saved.
    meshExportPath = str(Path(exportDir) / meshName)

    # Export the project’s base mesh as an FBX.
    # This ensures Unreal has the correct 3D geometry associated with the textures.
    substance_painter.export.export_mesh(meshExportPath, substance_painter.export.MeshExportOption.BaseMesh)

    # Get the directory where the plugin’s supporting Python modules are stored.
    # We need this to locate the UnrealUtilities.py script used for Unreal communication.
    pluginDir = Path(__file__).parent.parent
    libPath = str(pluginDir / "modules" / "UnrealUtilities.py")

    # Open the UnrealUtilities.py file and read all of its lines.
    # This allows us to append an import command that Unreal will execute.
    with open(libPath, "r") as libFile:
        lines = libFile.readlines()
    
    # Replace Windows-style backslashes with forward slashes for Unreal compatibility.
    exportDir = exportDir.replace("\\", "/")

    # Add a command that calls UnrealUtilities().ImportFromDir() with the export directory path.
    # This tells Unreal Engine to import everything we just exported from Substance.
    lines.append(f"\nUnrealUtilities().ImportFromDir('{exportDir}')")

    # Combine all the lines back into a single string command.
    command = "".join(lines)
    print(command)  # Print command for debugging, showing what will be sent to Unreal.

    # Run the Unreal command in a separate thread to keep Substance Painter responsive.
    # This prevents UI freezing while communicating with Unreal Engine.
    thread = threading.Thread(target=SendComandToUnrealEngine, args=(command,))
    thread.start()


def SendComandToUnrealEngine(command):
    try:
        # Create a RemoteExecution object to communicate with Unreal Engine.
        # This establishes a network connection that allows command execution in Unreal.
        remoteExc = remote_execution.RemoteExecution()
        
        # Start the remote execution service to prepare Unreal to receive commands.
        remoteExc.start()
        
        # Open a command connection with all available remote Unreal nodes.
        # This step is required before sending any commands.
        remoteExc.open_command_connection(remoteExc.remote_nodes)
        
        # Send the command string (which runs UnrealUtilities.ImportFromDir) to Unreal.
        remoteExc.run_command(command)
        
        # Stop the remote execution service once the command is finished.
        # This safely closes the connection and cleans up.
        remoteExc.stop()

    except Exception as e:
        # Catch and print any errors that occur during communication with Unreal.
        # Helps with debugging if something goes wrong during transfer.
        print("Error when sending command to unreal: {e}")


def start_plugin():
    # Log that the Substance-to-Unreal plugin is starting.
    # Useful for confirming initialization in the console.
    print("start substance to ue")

    # Create a menu action labeled "Send to Unreal Engine".
    # When clicked, it triggers the SendToUnrealEngine() function.
    sendToUnrealAction = QAction("Send to Unreal Engine", triggered=SendToUnrealEngine)

    # Add the action to Substance Painter’s File menu for easy access.
    # This integrates our custom export function directly into the UI.
    substance_painter.ui.add_action(substance_painter.ui.ApplicationMenu.File, sendToUnrealAction)

    # Store a reference to the created action, so we can later remove it on plugin shutdown.
    substance_painter.ui.sendToUnrealAction = sendToUnrealAction


def close_plugin():
    # Log that the Substance-to-Unreal plugin is closing.
    # Lets the user know the plugin has been properly unloaded.
    print("closing substance to ue")
