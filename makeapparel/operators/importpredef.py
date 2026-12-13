#!/usr/bin/python
# -*- coding: utf-8 -*-

import bpy
import os
from .markasbase import markAsBase
from .preparegroups import prepareGroups

class MHC_OT_Predefined(bpy.types.Operator):
    """load predefined meshes from blend-file"""
    bl_idname = "makeapparel.importpredef"
    bl_label = "Import predefined base"
    bl_options = {'REGISTER'}
    @classmethod
    def poll(cls, context):
        return (context.scene.MH_predefinedMeshes != "---")

    def execute(self, context):
        oldnames = []
        for obj in context.scene.objects:
            oldnames.append (obj.name)
        (filepath, obj) = os.path.split(context.scene.MH_predefinedMeshes)
        print("append " + filepath + '/Object/' + obj)
        bpy.ops.wm.append(directory=filepath + '/Object/', link=False, autoselect=True, filename=obj)

        #
        # get all objects and figure out the new mesh, set this to base and set scale
        # to decimeter
        #
        newObj = None
        for obj in context.scene.objects:
            if obj.name not in oldnames:
                newObj = obj
                break

        if newObj is not None:
            context.view_layer.objects.active = newObj
            text = markAsBase(context)
            prepareGroups(context)
            if hasattr(bpy.context.scene, "MhScaleMode"):
                bpy.context.scene.MhScaleMode = "DECIMETER"
            self.report({'INFO'}, text)
        return {'FINISHED'}

