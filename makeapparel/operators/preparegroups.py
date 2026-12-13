#!/usr/bin/python
# -*- coding: utf-8 -*-

import bpy
from ..core_functionality import _loadMeshJson

def prepareGroups(context):
    if not hasattr (context, "object"):
        return
    baseObj = None
    for obj in context.scene.objects:
        if hasattr(obj, "MhObjectType"):
            if obj.MhObjectType == "Basemesh":
                baseObj = obj
                break
    if baseObj is None:
        return
    max_index = len(baseObj.data.vertices)
    (meshtype, jlines) = _loadMeshJson(baseObj)
    for gname, item in jlines["create_groups"].items():

        # check if this group should be considered at all
        #
        if "min" in item:
            if item["min"] >= max_index:
                continue
        
        vgroup = baseObj.vertex_groups.get(gname)

        # this is a debug option
        #
        if "debug" in item:
            vert_indices = [
                v.index for v in baseObj.data.vertices
                if any(g.group == vgroup.index for g in v.groups)
            ]

            print(f"Vertices in '{gname}' ({len(vert_indices)} total):")
            cnt = 0
            for v in vert_indices:
                print (str(v)+ ",", end="")
                cnt += 1
                if cnt ==  15:
                    print ("")
                    cnt = 0
                else:
                    print (" ", end="")

        # first delete existing group
        #
        if vgroup:
            baseObj.vertex_groups.remove(vgroup)

        # create new group
        #
        vgroup = baseObj.vertex_groups.new(name=gname)

        # now assign vertices by range or by verts or by subtraction of verts from range
        #
        if "range" in item:
            gprange = item["range"]
            if gprange in jlines["groups_by_range"]:
                vrange = jlines["groups_by_range"][gprange]
                start = max(0, vrange[0])
                end = min(vrange[1] + 1, max_index)
                indices = list(range(start, end))
                vgroup.add(indices, 1.0, 'REPLACE')
        elif "groupverts" in item:
            gverts = item["groupverts"]
            if gverts in jlines["groups_by_verts"]:
                verts = jlines["groups_by_verts"][gverts]
                vgroup.add(verts, 1.0, 'REPLACE')
        elif "substract" in item:
            substract = item["substract"]
            gprange = substract[0]
            if gprange not in jlines["groups_by_range"]:
                continue

            donot = substract[1]
            if donot not in jlines["groups_by_verts"]:
                continue
            skipverts = set(jlines["groups_by_verts"][donot])
            vrange = jlines["groups_by_range"][gprange]
            start = max(0, vrange[0])
            end = min(vrange[1] + 1, max_index)
            indices = [i for i in range(start, end) if i not in skipverts]
            vgroup.add(indices, 1.0, 'REPLACE')
        elif "verts" in item:
            vgroup.add(item["verts"], 1.0, 'REPLACE')

        # assign color
        #
        if "color" in item:
            colval = item["color"] 
            matname = item["matname"] 
            #
            # check if material is already assigned, if not create it
            #
            mat = bpy.data.materials.get(matname)
            if mat is None:
                mat = bpy.data.materials.new(name=matname)
                baseObj.data.materials.append(mat)
                mat_index = len(baseObj.data.materials) - 1
            else:
                mat_index = baseObj.material_slots.find(matname)

                # check if slot is available, if not it must be appended first
                #
                if mat_index == -1:
                    baseObj.data.materials.append(mat)
                    mat_index = len(baseObj.data.materials) - 1
            mat.diffuse_color = (colval[0], colval[1], colval[2], 1.0)

            group_verts = {v.index for v in baseObj.data.vertices if any(g.group == vgroup.index for g in v.groups)}
            for poly in baseObj.data.polygons:
                if all(v in group_verts for v in poly.vertices):
                    poly.material_index = mat_index
            if mat.use_nodes:
                # Find the Principled BSDF node (works even if the node was renamed)
                bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bsdf:
                    bsdf.inputs["Base Color"].default_value = mat.diffuse_color

    # create logical meshgroup
    #
    if hasattr(baseObj, "MhMeshType"):
        meshgroup = "_mesh_" + baseObj.MhMeshType
    else:
        meshgroup = "_mesh_hm08"
    if baseObj.vertex_groups.get(meshgroup) is None:
        baseObj.vertex_groups.new(name=meshgroup)

class MHC_OT_AssignAttributes(bpy.types.Operator):
    """Mark this object to be used as basemesh"""
    bl_idname = "makeapparel.assign_attributes"
    bl_label = "Assign attributes from config to base"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(self, context):
        return context.active_object is not None and context.active_object.type == 'MESH'

    def execute(self, context):
        prepareGroups(context)
        self.report({'INFO'}, "Attributes assigned")
        return {'FINISHED'}

