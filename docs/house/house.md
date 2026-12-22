# House map

16 Kingsley Drive, Cheadle Hulme. Base plan: `floorplan-agent-2025.jpeg` (Lens
Media, April 2025 listing; still accurate, not to scale). This file records what
Home Assistant can't: where rooms are, which way their windows face, and where
lights, switches and sensors sit. Keep it in step when devices are added or moved.

## Orientation

On the plan, up is roughly north-north-east (the arrow is about 30° clockwise
of up), so:

| Plan side | Faces (approx.) | Sun |
|---|---|---|
| Bottom (front, street) | SSW | strongest; late morning to evening |
| Right | ESE | morning |
| Top (back) | NNE | little direct sun |
| Left | WNW | summer evenings |

## Downstairs (HA floor: Downstairs)

| Room on plan | HA area | Windows (facing) | Lights | Switches / remotes | Sensors |
|---|---|---|---|---|---|
| Open plan kitchen/living | `family_room`, `kitchen` | French doors + side windows (WNW), window + French doors (ESE), 4 roof lights | `light.family_room_lamp`, `light.family_room_main_1`…`_6` (group `light.family_room_main_lights`); kitchen: `light.kitchen_cabinet_strip_left` and `_right` (Hue LightStrip Plus on top of the cabinets in the top left and top right corners, either side of the hob, uplighting the vaulted ceiling; powered by Kitchen relay 1 L2, `switch.kitchen_cabinet_strips_power`, detached from its wall switch and always on), `switch.kitchen_top_strip` (plain strip along the top of the kitchen, Kitchen relay 1 L1, on/off only) | Family room switch 1 (Hue dimmer); kitchen wall switch → Kitchen relay 1 (Sonoff MINI-ZB2GS: L1 top strip, L2 detached); wall rockers for the spots, two-way (being replaced with GM2002BKAB) | Family room multi-sensor; Kitchen multi-sensor (temp/humidity) |
| Passage from family room to study | `study_hallway` | none | `light.study_hallway_wall_light_1`, `_2` | Study hallway tap dial (controls the family room spots) | |
| Study | `study` | 2 windows (SSW) | `light.study_lamp` | Study lamp switch (Hue dimmer gen 2) | |
| Dining room | `dining_room` | French doors (NNE) | `light.dining_room_lamp`, `light.dining_room_main_lights`, `light.dining_room_wall_lights` (wall dimmers) | Dining room switch (4-button) | |
| Front room (bay) | `front_room` | bay (SSW) | `light.front_room_main_lights` (3 dim-to-warm filament bulbs) | Repenic RD-250ZG wall dimmer (the light entity itself) | Front room multi-sensor |
| Hallway | `hallway` | window at the back end (NNE); porch at the front | none in HA yet | | Hallway hue motion, Hallway hue motion 2 (both have lux) |
| Under the stairs (St) | `under_the_stairs` | none | | | Zigbee2MQTT coordinator, multi-sensor |
| Utility room | `utility` | window (SSW), back door (ESE) | | | Utility room multi-sensor |
| WC | – | none | | | |
| Workshop | `workshop` | doors (WNW) | Workshop main lights (Sonoff ZBMINIR2 behind the wall switch) | wall switch | Workshop motion (Aqara, lux) |

## Upstairs (HA floor: Upstairs)

| Room on plan | HA area | Windows (facing) | Lights | Switches / remotes | Sensors |
|---|---|---|---|---|---|
| Bedroom (front, bay) + walk-in wardrobe + en-suite | `bedroom` | bay (SSW); en-suite window (NNE) | `light.bedroom_lamp` | Bedroom switch, Bedroom switch 2 (Hue dimmers) | Bedroom multi-sensor |
| Bedroom (back right) | – | NNE and ESE | | | |
| Bedroom (front right) | – | ESE and SSW | | | |
| Bedroom (small, front) | – | SSW | | | |
| Bathroom | – | NNE | | | |
| Landing | – | roof light over the stairs | | | |

## Daylight sensing notes

- The only lux sensors are the two hallway Hue motion sensors; the hallway's
  light comes mostly from its NNE window, so it is a poor proxy for the front
  rooms.
- Front (SSW) rooms brighten far earlier than the dining room (NNE); the family
  room's roof lights make it the brightest. Thresholds need to be per room or
  per side.

## To fill in

- Wall switches: location, which lights, one- or two-way, neutral in the box.
- Exact positions of the lamps and sensors within each room.

## Device map

Exact positions live in the "Kingsley Drive device map" artifact
(https://claude.ai/artifact/QhyPh47bv57ep2pYj5uHzf, source `planner/index.html`).
Its `items` collection holds one document per device: name, kind, entity, note,
and x/y as fractions of `floorplan-agent-2025.jpeg` (0–1 from the top-left; the
ground floor is the left half, the first floor the right). `devices.json` is a
snapshot of it; refresh it after moving things on the map.
