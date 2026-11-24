// banjo-nx (2026-10-29): title update 3's files (title_update.h).
#include "renut_engine/title_update.h"

#include <cstdlib>
#include <system_error>

#include <rex/filesystem.h>
#include <rex/logging.h>
#include <rex/system.h>

namespace banjo::title_update {

namespace fs = std::filesystem;

void ConfigurePaths(rex::PathConfig &paths) {
  std::error_code ec;
  if (paths.update_data_root.empty()) {
    const fs::path candidates[] = {
        rex::filesystem::GetExecutableFolder() / "update",
        paths.game_data_root.empty() ? fs::path() : paths.game_data_root.parent_path() / "update",
        paths.game_data_root.empty() ? fs::path() : paths.game_data_root / "update",
    };
    // ssasr-nx (2026-11-25): a folder holding a known title update's data file: N&B's db_index.txt, or Sonic & SEGA
    // All-Stars Racing's Resource/patch1.xpac (Title Update #2's archive, which the game opens as
    // Update:\Resource\patch1.xpac). Before, only db_index.txt was looked for, so this game's update: was never mounted.
    const char *const markers[] = {"db_index.txt", "Resource/patch1.xpac"};
    for (const fs::path &c : candidates) {
      bool found = false;
      for (const char *marker : markers)
        found = found || (!c.empty() && fs::exists(c / marker, ec));
      if (found) {
        paths.update_data_root = c;
        break;
      }
    }
  }
  if (paths.update_data_root.empty())
    REXLOG_WARN("[title update] no update folder (update_data_root, or \"update\" next to the NRO / exe or the game "
                "folder, holding the update's data: Resource/patch1.xpac): the update's data is not there");
  else
    REXLOG_INFO("[title update] update data: {}", rex::path_to_utf8(paths.update_data_root));
  if (!paths.game_data_root.empty() && !fs::exists(paths.game_data_root / "default.xexp", ec)) {
    // The recompiled code is title update 3's: the base XEX's image would not match it at all.
    REXLOG_ERROR("[title update] {} has no default.xexp. The recompiled code is the title update's: put the update's "
                 "default.xexp next to default.xex (and its data files in the update folder)",
                 rex::path_to_utf8(paths.game_data_root));
    rex::ShowSimpleMessageBox(rex::SimpleMessageBoxType::Error,
                              "This port needs the game's title update: put the update's default.xexp next to default.xex in the "
                              "game folder, and its data files (Resource/patch1.xpac) in an \"update\" folder "
                              "next to banjo-nx.");
  }
}

}  // namespace banjo::title_update
