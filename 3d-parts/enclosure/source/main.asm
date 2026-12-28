partdown 3
assembly "araTrain controller enclosure" {
  // The box for the main board, open at its right end for the sound board's box (or the end panel)
  use box = part("enclosure_base.part")
  use board = part("main_board.part")
  joint board_in = fixed(box.board_seat, board.base, same_way: true)
  use lid = part("enclosure_lid.part")
  joint lid_on = fixed(box.lid_seat, lid.base, same_way: true)
  // The sound board's box, joined on at the open end, with the sound board plugged onto the main board's header
  use sound_box = part("sound_base.part")
  joint joined = fixed(box.open_end, sound_box.open_end)
  use sound_board = part("sound_board.part")
  joint sound_board_in = fixed(sound_box.board_seat, sound_board.base, same_way: true)
  use sound_lid = part("sound_lid.part")
  joint sound_lid_on = fixed(sound_box.lid_seat, sound_lid.base, same_way: true)
  // The end panel closes the controller box when it's used without the sound box: shown here set aside
  use panel = part("end_panel.part")
  frame panel_spare = place(origin: [0, -150 mm, 0], z: [0, 0, 1], x: [1, 0, 0])
  joint panel_aside = fixed(panel_spare, panel.base, same_way: true)
  check no_collisions(sweep: [])
}
