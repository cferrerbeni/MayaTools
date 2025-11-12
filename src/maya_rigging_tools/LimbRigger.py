import maya.cmds as mc
import maya.OpenMayaUI as omui
import maya.mel as mel
from maya.OpenMaya import MVector
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QLineEdit, QMessageBox
from PySide6.QtCore import Qt
from shiboken6 import wrapInstance

def GetMayaMainWindow()->QMainWindow:
    mayaMainWindow = omui.MQtUtil.mainWindow()
    mayaMainWindow = wrapInstance(int(mayaMainWindow), QMainWindow)
    return mayaMainWindow

def RemoveWidgetWithName(name):
    for widget in GetMayaMainWindow().findChildren(QWidget, name):
        widget.deleteLater()

class LimbRigger:
    def __init__(self):
        self.root = ""
        self.mid = ""
        self.end = ""
        self.ctrlSize = 20
        self.overrRed = 0.0
        self.overrGreen = 0.0
        self.overrBlue = 0.0
    
    def CreateBoxController(self, name):
        #command line given when you trace a curve around cube
        mel.eval(f"curve -n {name} -d 1 -p -0.5 0.5 0.5 -p 0.5 0.5 0.5 -p 0.5 0.5 -0.5 -p -0.5 0.5 -0.5 -p -0.5 0.5 0.5 -p -0.5 -0.5 0.5 -p -0.5 -0.5 -0.5 -p -0.5 0.5 -0.5 -p -0.5 -0.5 -0.5 -p 0.5 -0.5 -0.5 -p 0.5 0.5 -0.5 -p 0.5 -0.5 -0.5 -p 0.5 -0.5 0.5 -p 0.5 0.5 0.5 -p 0.5 -0.5 0.5 -p -0.5 -0.5 0.5 -k 0 -k 1 -k 2 -k 3 -k 4 -k 5 -k 6 -k 7 -k 8 -k 9 -k 10 -k 11 -k 12 -k 13 -k 14 -k 15 ;")
        mc.scale(self.ctrlSize,self.ctrlSize,self.ctrlSize, name)
        mc.makeIdentity(apply = True) #Freeze Transformation
        grpName = name + "_grp"
        mc.group(name, n=grpName)
        return name, grpName

    def InitializeJntsFromSelection(self):
        selection = mc.ls(sl=True, type="joint")
        if len(selection) < 3:
            raise Exception("wrong selection! Select root, middle, and end joint of limb")
        
        root = selection[0]
        mid = selection[1]
        end = selection[2]

        rootChildren = mc.listRelatives(root, type="joint", c=True)
        if mid not in rootChildren:
            raise Exception(f"Wrong Selection!{mid} is not a child of {root}.")
        
        midChildren = mc.listRelatives(mid, type = "joint", c=True)
        if end not in midChildren:
            raise Exception(f"Wront selection! {end} is not a child of {mid}")
        
        self.root = root
        self.mid = mid
        self.end = end

    def makeFKControllerForJnt(self, jntName):
        ctrlName = "ac_" + jntName
        ctrlGrpName = ctrlName + "_grp"

        mc.circle(n=ctrlName, nr=(1,0,0), r=self.ctrlSize)
        mc.group(ctrlName, n = ctrlGrpName)

        mc.matchTransform(ctrlGrpName, jntName)
        mc.orientConstraint(ctrlName, jntName)

        return ctrlName, ctrlGrpName

    def RigLimb(self):
        if self.root == "" or self.mid == "" or self.end == "":
            raise Exception("Please set the joints first!!")
        print(f"Rigging limb with {self.root}, {self.mid}, {self.end}")
        rootCtrl, rootCtrlGrp = self.makeFKControllerForJnt(self.root)
        midCtrl, midCtrlGrp = self.makeFKControllerForJnt(self.mid)
        endCtrl, endCtrlGrp = self.makeFKControllerForJnt(self.end)

        mc.parent(midCtrlGrp, rootCtrl)
        mc.parent(endCtrlGrp, midCtrl)

        ikEndCtrl, ikEndCtrlGrp = self.CreateBoxController("ac_ik" +self.end)
        mc.matchTransform(ikEndCtrlGrp, self.end)

        rootPos: MVector = self.GetObjPosition(self.root)
        endPos: MVector = self.GetObjPosition(self.end)

        #figure out ik handle name
        ikHandle = "ikHandle_" + self.end
        # creates ik handle, sj means starting joint of ik, ee is end joint of ik
        mc.ikHandle(n = ikHandle, sj = self.root, ee =self.end, sol ="ikRPsolver")

        # mc.getAttr returns the values of the attribute, [0] means we are getting the first one
        ikPoleVectorCoords = mc.getAttr(f"{ikHandle}.poleVector")[0]
        print(ikPoleVectorCoords)
        ikPoleVector = MVector(ikPoleVectorCoords[0], ikPoleVectorCoords[1],ikPoleVectorCoords[2])
        ikPoleVector.normalize()

        #Arm Dir
        armVector: MVector = endPos - rootPos

        armLength: float = armVector.length()
        armVector.normalize()#breaks down vector scale to smallest possible coordinate while maintaining direction to make it easier to multiply by

        #Pole Vector Position - Locator
        polevectorPos = rootPos + (ikPoleVector + armVector) * armLength / 2

        poleVectorCtrl = "ac_ik_" + self.mid
        mc.spaceLocator(n=poleVectorCtrl)


        poleVectorCtrlGrp = poleVectorCtrl + "_grp"
        mc.group(poleVectorCtrl, n=poleVectorCtrlGrp)

        mc.setAttr(f"{poleVectorCtrlGrp}.translate", polevectorPos[0], polevectorPos[1], polevectorPos[2], typ="double3")
        mc.poleVectorConstraint(poleVectorCtrl, ikHandle)

        #sideLabel ="_l_" if rootPos[0] > 0 else "_r_" #Takes root pos and measures x coordinate being positive or negative to determine left or right side.
        ikfkBlendCtrl = "ac_ikfk_blend" + self.root
        ikfkBlendCtrl, ikfkBlendCtrlGrp = self.CreatePlusShapedController(ikfkBlendCtrl)#These two variables are equal to same thing??

        ikfkBlendPos = rootPos + MVector(rootPos[0],0,0)
        mc.setAttr(f"{ikfkBlendCtrlGrp}.translate", ikfkBlendPos[0],ikfkBlendPos[1],ikfkBlendPos[3], typ="double3")

        ikfkBlendAttrName= "ikfkBlend"
        mc.addAttr(ikfkBlendCtrl, ln=ikfkBlendAttrName, min=0, max=1, k=True)

        orientConstraint = mc.orientConstraint(ikEndCtrl, self.end)[0]

        ikfkBlendAttrPath = f"{ikfkBlendCtrl}.{ikfkBlendAttrName}"

        mc.expression(s=f"{ikHandle}.ikBlend={ikfkBlendAttrPath}")
        mc.expression(s=f"{ikEndCtrlGrp}.v={ikfkBlendAttrPath}")
        mc.expression(s=f"{poleVectorCtrlGrp}.v={ikfkBlendAttrPath}")
        mc.expression(s=f"{rootCtrlGrp}.v=1-{ikfkBlendAttrPath}")
        mc.expression(s=f"{orientConstraint}.{endCtrl}W0=1-{ikfkBlendAttrPath}")
        mc.expression(s=f"{orientConstraint}.{ikEndCtrl}W1={ikfkBlendAttrPath}")

        mc.parent(ikHandle, ikEndCtrl)
        mc.setAttr(f"{ikHandle}.v",0)

        topGrpName = self.root + "_rig_grp"
        mc.group(rootCtrlGrp, ikEndCtrlGrp, poleVectorCtrlGrp, ikfkBlendCtrlGrp, n=topGrpName)
        mc.setAttr(f"{topGrpName}.overrideEnabled", 1)
        mc.setAttr(f"{topGrpName}.overrideRGBColors", 1)
        mc.setAttr(f"{topGrpName}.overrideColorR", self.overrRed)
        mc.setAttr(f"{topGrpName}.overrideColorG", self.overrGreen)
        mc.setAttr(f"{topGrpName}.overrideColorB", self.overrBlue)

        



    def CreatePlusShapedController(self, name):
        mel.eval(f"curve -n {name} -d 1 -p -3 1 0 -p -1 1 0 -p -1 3 0 -p 1 3 0 -p 1 1 0 -p 3 1 0 -p 3 -1 0 -p 1 -1 0 -p 1 -3 0 -p -1 -3 0 -p -1 -1 0 -p -3 -1 0 -p -3 1 0 -k 0 -k 1 -k 2 -k 3 -k 4 -k 5 -k 6 -k 7 -k 8 -k 9 -k 10 -k 11 -k 12 ;")
        grpName = name + "_grp"
        mc.group(name, n=grpName)
        return name, grpName

    def GetObjPosition(self, objectName)->MVector:
        # q means query, t means translate, ws means worldspace, it returns a list of 3 values for x,y,z
        position = mc.xform(objectName, q=True, t=True, ws=True)
        print(position)
        # construct a MVector using the x,y,z position from the position list
        return MVector(position[0], position[1], position[2])

class LimbRiggerWidget(QWidget):
    def __init__(self):
        super().__init__(parent=GetMayaMainWindow())
        RemoveWidgetWithName(self.GetObjectUniqueHash())
        self.setWindowTitle("Limb Rigging Tools")
        self.setWindowFlags(Qt.WindowType.Window)
        self.setObjectName(self.GetObjectUniqueHash())

        self.limbRigger = LimbRigger()#User communicates with Front End(Widget) and Front end(Widget) communicates with Back End(LimbRigger) for us.

        self.masterLayout = QVBoxLayout()
        self.setLayout(self.masterLayout)

        hintLabel = QLabel("Select the root, mid, and end joint of the limb")
        self.masterLayout.addWidget(hintLabel)

        self.selectionText = QLineEdit(enabled=False)
        self.masterLayout.addWidget(self.selectionText)

        assignSelectionBtn = QPushButton("Set Joints")
        assignSelectionBtn.clicked.connect(self.AssignSelectionBtnClicked)
        self.masterLayout.addWidget(assignSelectionBtn)

        self.ctrlSizeLayout = QVBoxLayout()
        self.masterLayout.addLayout(self.ctrlSizeLayout)
        self.ctrlSizeTitleLabel = QLabel("--------- Controller Size ---------")
        self.ctrlSizeTitleLabel.setAlignment(Qt.AlignCenter)
        self.ctrlSizeLayout.addWidget(self.ctrlSizeTitleLabel)

        #Slider Start
        self.ctrlSizeSlider = QSlider(Qt.Horizontal)
        self.ctrlSizeSlider.setValue(self.limbRigger.ctrlSize) #Makes starting value the default value of the ctrl size, consistency.
        self.ctrlSizeLayout.addWidget(self.ctrlSizeSlider)
        #Slider Label
        self.ctrlSizeLabel = QLabel(f"Rad: {self.ctrlSizeSlider.value()}")
        self.ctrlSizeLayout.addWidget(self.ctrlSizeLabel)
        #Connect Value change to function and updates both ctrl size and label for slider
        self.ctrlSizeSlider.valueChanged.connect(self.CtrlSizeValueChanged)
        #Slider End
        #Color Override Layout
        self.colorOverrideLayout = QVBoxLayout()
        self.masterLayout.addLayout(self.colorOverrideLayout)
        self.ColorOverrideLabel = QLabel("--------- Color Override RGB ---------")
        self.ColorOverrideLabel.setAlignment(Qt.AlignCenter)
        self.colorOverrideLayout.addWidget(self.ColorOverrideLabel)
        # R Slider
        self.redSlider = QSlider(Qt.Horizontal)
        self.redSlider.setRange(0, 10)
        self.colorOverrideLayout.addWidget(self.redSlider)

        self.redSliderLabel = QLabel(f"R: {self.redSlider.value()}")
        self.colorOverrideLayout.addWidget(self.redSliderLabel)
        self.redSlider.valueChanged.connect(self.CtrlColorOverride)
        # R Slider End
        
        # G Slider
        self.greenSlider = QSlider(Qt.Horizontal)
        self.greenSlider.setRange(0, 10)
        self.colorOverrideLayout.addWidget(self.greenSlider)

        self.greenSliderLabel = QLabel(f"G: {self.greenSlider.value()}")
        self.colorOverrideLayout.addWidget(self.greenSliderLabel)
        self.greenSlider.valueChanged.connect(self.CtrlColorOverride)
        # G Slider End
        
        # B Slider
        self.blueSlider = QSlider(Qt.Horizontal)
        self.blueSlider.setRange(0, 10)
        self.colorOverrideLayout.addWidget(self.blueSlider)

        self.blueSliderLabel = QLabel(f"B: {self.blueSlider.value()}")
        self.colorOverrideLayout.addWidget(self.blueSliderLabel)
        self.blueSlider.valueChanged.connect(self.CtrlColorOverride)
        # B Slider End

        rigLimbBtn = QPushButton("Rig Limb")
        rigLimbBtn.clicked.connect(self.RigLimbBtnClicked)
        self.masterLayout.addWidget(rigLimbBtn)

    def CtrlSizeValueChanged(self, value):
        self.ctrlSizeLabel.setText(f"Rad: {value}")
        self.limbRigger.ctrlSize = value

    def CtrlColorOverride(self):
        #Create Sliders for R G B values and connect them to overrRed Green and Blue variables in limb Rigger
                # Read from sliders directly
        red = self.redSlider.value()
        green = self.greenSlider.value()
        blue = self.blueSlider.value()

        # Update labels
        self.redSliderLabel.setText(f"R: {red / 10}")
        self.greenSliderLabel.setText(f"G: {green / 10}")
        self.blueSliderLabel.setText(f"B: {blue / 10}")

        # Apply to limbRigger
        self.limbRigger.overrRed = red / 10
        self.limbRigger.overrGreen = green / 10
        self.limbRigger.overrBlue = blue / 10
        

    def RigLimbBtnClicked(self):
        try:
            self.limbRigger.RigLimb()
        except Exception as e:
            QMessageBox.critical(None, "Error", f"{e}")
        
    def AssignSelectionBtnClicked(self):
        try:
            self.limbRigger.InitializeJntsFromSelection()
            self.selectionText.setText(f"{self.limbRigger.root},{self.limbRigger.mid},{self.limbRigger.end}")
        except Exception as e:
            QMessageBox.critical(None, "Error", f"{e}")


    def GetObjectUniqueHash(self):
        return "da578ca2c173510ddcefa153e5c3da1e"

def Run():
    limbRiggerWidget = LimbRiggerWidget() #DON'T SET VARIABLE NAMES TO BE THE SAME AS CLASS/FUNCTION NAMES
    limbRiggerWidget.show()
