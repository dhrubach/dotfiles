-- Pull in the wezterm API
local wezterm = require 'wezterm'

-- This will hold the configuration.
local config = wezterm.config_builder()

-- This is where you actually apply your config choices.

-- changing the initial geometry for new windows:
config.initial_cols = 120
config.initial_rows = 30

-- changing the font size and color scheme.
config.font = wezterm.font('FiraCode Nerd Font', { weight = 'Light', italic = true })
config.font_size = 14
config.color_scheme = 'MaterialDesignColors'

-- Hides the standard window frame while keeping the tab bar and window controls
config.window_decorations = "RESIZE"

-- Hides the title text that appears on the tab bar / top area
config.hide_tab_bar_if_only_one_tab = true
config.use_fancy_tab_bar = false

-- Spawn a bash shell in login mode
config.default_prog = { os.getenv('LOCALAPPDATA') .. '\\Programs\\Git\\bin\\bash.exe', '--login', '-i' }

-- retro tab bar
config.colors = {
  tab_bar = {
    -- The color of the strip that goes along the top of the window
    -- (does not apply when fancy tab bar is in use)
    background = '#0b0022',

    -- The active tab is the one that has focus in the window
    active_tab = {
      -- The color of the background area for the tab
      bg_color = '#0a230e',
      -- The color of the text for the tab
      fg_color = '#c0c0c0',

      -- Specify whether you want "Half", "Normal" or "Bold" intensity for the
      -- label shown for this tab.
      -- The default is "Normal"
      intensity = 'Bold',

      -- Specify whether you want "None", "Single" or "Double" underline for
      -- label shown for this tab.
      -- The default is "None"
      underline = 'None',

      -- Specify whether you want the text to be italic (true) or not (false)
      -- for this tab.  The default is false.
      italic = false,

      -- Specify whether you want the text to be rendered with strikethrough (true)
      -- or not for this tab.  The default is false.
      strikethrough = false,
    },

    -- Inactive tabs are the tabs that do not have focus
    inactive_tab = {
      bg_color = '#1b1032',
      fg_color = '#808080',

      -- The same options that were listed under the `active_tab` section above
      -- can also be used for `inactive_tab`.
    },

    -- You can configure some alternate styling when the mouse pointer
    -- moves over inactive tabs
    inactive_tab_hover = {
      bg_color = '#3b3052',
      fg_color = '#909090',
      italic = true,

      -- The same options that were listed under the `active_tab` section above
      -- can also be used for `inactive_tab_hover`.
    },

    -- The new tab button that let you create new tabs
    new_tab = {
      bg_color = '#1b1032',
      fg_color = '#808080',

      -- The same options that were listed under the `active_tab` section above
      -- can also be used for `new_tab`.
    },

    -- You can configure some alternate styling when the mouse pointer
    -- moves over the new tab button
    new_tab_hover = {
      bg_color = '#355230',
      fg_color = '#909090',
      italic = true,

      -- The same options that were listed under the `active_tab` section above
      -- can also be used for `new_tab_hover`.
    },
  },
}

wezterm.on(
  'format-tab-title',
  function(tab, tabs, panes, config, hover, max_width)
    local pane = tab.active_pane
    -- pane.title usually reflects the running process or last executed command title
    local title = pane.title
    
    -- Customize how the tab looks (e.g., adding the tab index)
    return {
      { Text = ' ' .. (tab.tab_index + 1) .. ' ' },
    }
  end
)

-- Key bindings for splitting panes and closing the active pane
config.keys = {
  -- Split horizontally
  {
    key = 'h',
    mods = 'CTRL|SHIFT',
    action = wezterm.action.SplitHorizontal { domain = 'CurrentPaneDomain' },
  },
  -- Split vertically
  {
    key = 'v',
    mods = 'CTRL|SHIFT',
    action = wezterm.action.SplitVertical { domain = 'CurrentPaneDomain' },
  },
  -- Close/Kill the active pane
  {
    key = 'w',
    mods = 'CTRL|SHIFT',
    action = wezterm.action.CloseCurrentPane { confirm = false },
  },
  -- Copy selected text to clipboard
  {
    key = 'c',
    mods = 'CTRL|ALT',
    action = wezterm.action.CopyTo 'Clipboard',
  },
  -- Paste text from clipboard
  {
    key = 'v',
    mods = 'CTRL|ALT',
    action = wezterm.action.PasteFrom 'Clipboard',
  },
  -- Open lazygit in a split on the right (pane closes when you quit lazygit)
  {
    key = 'g',
    mods = 'CTRL|SHIFT',
    action = wezterm.action.SplitPane {
      direction = 'Right',
      size = { Percent = 50 },
      command = { args = { 'lazygit' } },
    },
  },
  -- Open yazi in a split below
  {
    key = 'y',
    mods = 'CTRL|SHIFT',
    action = wezterm.action.SplitPane {
      direction = 'Down',
      size = { Percent = 40 },
      command = { args = { 'yazi' } },
    },
  },
}

-- print('WezTerm configuration loaded successfully!')

-- return the configuration to wezterm:
return config