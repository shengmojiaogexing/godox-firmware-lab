package io.github.shengmojiaogexing.openflashtrigger

import android.app.Application
import android.content.Context
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform

/**
 * 应用级启动：在任何 Keypatch 模块导入前初始化内容包目录并加载已安装的固件内容包。
 * 这样固件规则更新无需重装 APK；核心/UI 改动仍通过 APK 自更新。
 */
class OpenFlashApplication : Application() {
    companion object {
        private var activated = false

        // Application startup, the download worker and the firmware bridge
        // must see the same runtime and content pack even on a cold start.
        @Synchronized
        fun python(context: Context): Python {
            val app = context.applicationContext ?: context
            if (!Python.isStarted()) Python.start(AndroidPlatform(app))
            val instance = Python.getInstance()
            if (!activated) {
                // A missing optional content pack leaves the bundled rules active.
                runCatching {
                    instance.getModule("openflash_update").callAttr("activate_content", app.filesDir.absolutePath)
                }
                activated = true
            }
            return instance
        }
    }

    override fun onCreate() {
        super.onCreate()
        runCatching { python(this) }
    }
}
