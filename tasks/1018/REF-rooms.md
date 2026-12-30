# 1018s – Inside a building | Reading for 1018h

**Start at the openings.** A door seen open in the street shot must lead to the same floor, stair and first pool of light as the inside camera sees. For a product film reserve the product, its working space and the shot before spending space on optional furniture.

## From the outside in

1. Use [the building form](BUILDING-API.md) in metres. Take the part's actual outline minus yards, wall thickness and shafts. Floor level is its base plus the preceding storey heights. Keep the building frame through planning and transform once at the end. On a rear wall the along-wall direction can run right to left.
2. Take each placed opening and its slot from `B.openings`. Keep the actual jambs, head and sill. Reserve reveals and opening leaves. Project piers back into the plan as possible partition ends. A partition must land on solid wall or a designed mullion. Never centre it on a pane. Do this at **both** ends of a through partition. Skip party and buried joint walls as daylight sources.
3. Put entrance, landing and stair first. Connect a gallery door to the common route, a balcony door to a room, a stair light to the stair. Give each habitable room usable outside glass. Use the style's `light` depth to rank occupied positions. A blind slot or a borrowed view through a hall is poor evidence of daylight.
4. Reserve a vertical path beneath each roof chimney. Keep the foul stack separate. Fit a shared wet wall across floors before moving bedrooms around. Never cut a hole through a stair, a yard or another dwelling to rescue a layout.
5. Keep hand choices fixed. Try the other hand of the plan, then fewer subdivisions. If neither works, retain the outside and explain the failed constraint in `left_out`. Mark generated interiors guessed.

[Study 0755](../0755-study-building-generator.md) §6 found shallow houses troublesome with a straight stair. Keep its hall and walking check, but verify the **whole** route past the stair and through the furnished room, including a return trip with doors open. A clear rectangle just inside the entrance is insufficient.
