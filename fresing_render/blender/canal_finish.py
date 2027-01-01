"""Metre-scale masonry, aggregate and surface wear on canal meshes."""
from ..core.waterway_things.mesh import LOOKS


def dress(mat, key):
    colour, rough, pitch = LOOKS[key]
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    if key in ('stop', 'go'):
        shader.inputs['Emission Color'].default_value = (*colour, 1)
        shader.inputs['Emission Strength'].default_value = 3
        return
    geometry = nodes.new('ShaderNodeNewGeometry')
    pos = geometry.outputs['Position']
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1/pitch
    noise.inputs['Detail'].default_value = 4
    noise.inputs['Roughness'].default_value = .7
    join(pos, noise.inputs['Vector'])
    mix = nodes.new('ShaderNodeValToRGB')
    for el, val, scale in zip(mix.color_ramp.elements, (.25, .75), (.24, 1.55)):
        el.position, el.color = val, (*[c*scale for c in colour], 1)
    join(noise.outputs['Fac'], mix.inputs['Fac'])
    join(mix.outputs[0], shader.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .48
    bump.inputs['Distance'].default_value = min(.012, pitch*.085)
    join(noise.outputs['Fac'], bump.inputs['Height'])
    join(bump.outputs[0], shader.inputs['Normal'])
    if key == 'water':
        shader.inputs['IOR'].default_value = 1.333
        shader.inputs['Specular IOR Level'].default_value = 1
        bump.inputs['Distance'].default_value = .028
        noise.inputs['Detail'].default_value = 2.
    if key in ('brick', 'tile'):
        # Horizontal distance in the wall's plane, even on a north-south wall.
        axis = nodes.new('ShaderNodeVectorMath')
        axis.operation = 'CROSS_PRODUCT'
        join(geometry.outputs['Normal'], axis.inputs[0])
        axis.inputs[1].default_value = (0, 0, 1)
        along = nodes.new('ShaderNodeVectorMath')
        along.operation = 'DOT_PRODUCT'
        join(axis.outputs[0], along.inputs[0])
        join(pos, along.inputs[1])
        xyz = nodes.new('ShaderNodeSeparateXYZ')
        xy = nodes.new('ShaderNodeCombineXYZ')
        join(pos, xyz.inputs[0])
        join(along.outputs['Value'], xy.inputs[0])
        join(xyz.outputs[2], xy.inputs[1])
        brick = nodes.new('ShaderNodeTexBrick')
        join(xy.outputs[0], brick.inputs['Vector'])
        brick.inputs['Scale'].default_value = 1.
        brick.inputs['Brick Width'].default_value = .22
        brick.inputs['Row Height'].default_value = .065 if key == 'brick' else .17
        brick.inputs['Mortar Size'].default_value = .004
        brick.inputs['Mortar Smooth'].default_value = .85
        brick.inputs['Mortar'].default_value = (.22, .185, .144, 1)
        brick.inputs['Color2'].default_value = (.12, .038, .017, 1)
        join(mix.outputs[0], brick.inputs['Color1'])
        join(brick.outputs[0], shader.inputs['Base Color'])
        join(brick.outputs[1], bump.inputs['Height'])
        bump.invert = True
