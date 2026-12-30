package io.github.shengmojiaogexing.openflashtrigger

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.text.InputFilter
import android.text.InputType
import android.widget.Toast
import android.widget.EditText
import androidx.core.content.FileProvider
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean

/**
 * 启动时检查 OpenFlash 更新中心：
 * - 自动下载/验签并安装固件内容包（下次启动生效）；
 * - 展示服务器发布的更新公告；
 * - 发现新 APK 时提示下载并通过系统安装器覆盖升级（沿用现有签名）。
 */
object UpdateManager {
    private val started = AtomicBoolean(false)

    fun requireAuthorized(activity: Activity, onCancel: () -> Unit = {}, onAuthorized: () -> Unit) {
        if (activity.isFinishing || activity.isDestroyed) return
        Thread {
            try {
                val py = OpenFlashApplication.python(activity).getModule("mobile_studio_api")
                val access = JSONObject(py.callAttr("access_status_json", activity.filesDir.absolutePath).toString())
                activity.runOnUiThread {
                    if (activity.isFinishing || activity.isDestroyed) return@runOnUiThread
                    when {
                        access.optBoolean("authorized", false) -> onAuthorized()
                        !access.optBoolean("ok") || access.optBoolean("unavailable") ->
                            retryAccess(activity, "暂时无法确认授权，请检查网络后重试。", onCancel, onAuthorized)
                        !access.optBoolean("open") ->
                            retryAccess(activity, "当前已关闭新授权。已授权用户可以重新检查。", onCancel, onAuthorized)
                        else -> showAccess(activity, access.optString("qq_group", "546820728"), onCancel, onAuthorized)
                    }
                }
            } catch (e: Throwable) {
                activity.runOnUiThread {
                    if (!activity.isFinishing && !activity.isDestroyed)
                        retryAccess(activity, "暂时无法确认授权，请检查网络后重试。", onCancel, onAuthorized)
                }
            }
        }.start()
    }

    fun ensureChecked(activity: Activity) {
        if (!started.compareAndSet(false, true)) return
        Thread {
            try {
                val core = try {
                    activity.packageManager.getPackageInfo(activity.packageName, 0).versionName ?: "4.4.2"
                } catch (_: Throwable) {
                    "4.4.2"
                }
                val py = OpenFlashApplication.python(activity).getModule("mobile_studio_api")
                val json = py.callAttr("update_check_json", activity.filesDir.absolutePath, core).toString()
                val data = JSONObject(json)
                activity.runOnUiThread { handleResult(activity, data) }
            } catch (_: Throwable) {
                // 网络/更新中心异常时静默跳过，不阻塞主流程
            }
        }.start()
    }

    private fun retryAccess(activity: Activity, message: String, onCancel: () -> Unit, onAuthorized: () -> Unit) {
        AlertDialog.Builder(activity)
            .setTitle("软件授权")
            .setMessage(message)
            .setPositiveButton("重新检查") { _, _ -> requireAuthorized(activity, onCancel, onAuthorized) }
            .setNegativeButton("返回") { _, _ -> onCancel() }
            .setOnCancelListener { onCancel() }
            .show()
    }

    private fun showAccess(activity: Activity, group: String, onCancel: () -> Unit, onAuthorized: () -> Unit) {
        val input = EditText(activity).apply {
            hint = "授权码"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            filters = arrayOf(InputFilter.LengthFilter(64))
            isSaveEnabled = false
            if (Build.VERSION.SDK_INT >= 26) importantForAutofill = android.view.View.IMPORTANT_FOR_AUTOFILL_NO
        }
        val dialog = AlertDialog.Builder(activity)
            .setTitle("软件授权")
            .setMessage("请加入 QQ 群 $group 获取本轮授权码。")
            .setView(input)
            .setPositiveButton("验证", null)
            .setNegativeButton("返回") { _, _ -> onCancel() }
            .setOnCancelListener { onCancel() }
            .show()
        val button = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
        button.setOnClickListener {
            val code = input.text.toString().trim()
            if (code.isBlank()) {
                input.error = "请输入授权码"
                return@setOnClickListener
            }
            button.isEnabled = false
            input.isEnabled = false
            Thread {
                val result = runCatching {
                    val py = OpenFlashApplication.python(activity).getModule("mobile_studio_api")
                    JSONObject(py.callAttr("access_verify_json", activity.filesDir.absolutePath, code).toString())
                }.getOrNull()
                activity.runOnUiThread {
                    if (!dialog.isShowing || activity.isFinishing || activity.isDestroyed) return@runOnUiThread
                    if (result?.optBoolean("authorized") == true) {
                        dialog.dismiss()
                        onAuthorized()
                    } else {
                        input.isEnabled = true
                        input.error = result?.optString("error", "授权失败") ?: "授权失败，请联网重试"
                        button.isEnabled = true
                    }
                }
            }.start()
        }
    }

    private fun handleResult(activity: Activity, d: JSONObject) {
        if (activity.isFinishing) return
        val anns = d.optJSONArray("announcements")
        if (d.optBoolean("ok", false)) {
            val inst = d.optJSONObject("content_install")
            if (inst != null && inst.optBoolean("changed", false)) {
                Toast.makeText(
                    activity,
                    "固件内容包 v${inst.optString("version")} 已更新，重启 App 后生效",
                    Toast.LENGTH_LONG
                ).show()
            }
            val coreUpd = d.optJSONObject("core_update")
            if (coreUpd != null && coreUpd.length() > 0) {
                showAnnouncements(activity, anns, onDone = { promptCore(activity, coreUpd, d.optString("core_version", "4.4.2")) })
            } else {
                showAnnouncements(activity, anns)
            }
        } else {
            showAnnouncements(activity, anns)
        }
    }

    private fun showAnnouncements(activity: Activity, arr: JSONArray?, onDone: (() -> Unit)? = null) {
        if (arr == null || arr.length() == 0) {
            onDone?.invoke()
            return
        }
        val sb = StringBuilder()
        for (i in 0 until minOf(arr.length(), 5)) {
            val a = arr.getJSONObject(i)
            if (i > 0) sb.append("\n\n")
            sb.append("【${a.optString("title")}】\n")
            sb.append(a.optString("body"))
        }
        if (sb.length == 0) {
            onDone?.invoke()
            return
        }
        AlertDialog.Builder(activity)
            .setTitle("更新公告")
            .setMessage(sb.toString())
            .setPositiveButton("知道了") { _, _ -> onDone?.invoke() }
            .setOnCancelListener { onDone?.invoke() }
            .show()
    }

    private fun promptCore(activity: Activity, upd: JSONObject, coreVersion: String) {
        if (activity.isFinishing) return
        val ver = upd.optString("version")
        val notes = upd.optString("notes")
        AlertDialog.Builder(activity)
            .setTitle("发现新版本 v$ver")
            .setMessage(if (notes.isNotBlank()) notes else "新版本 Android 客户端可下载安装，内容包与本地数据将保留。")
            .setPositiveButton("下载并安装") { _, _ -> downloadAndInstall(activity, coreVersion) }
            .setNegativeButton("稍后", null)
            .show()
    }

    private fun downloadAndInstall(activity: Activity, coreVersion: String) {
        Toast.makeText(activity, "正在下载新版本...", Toast.LENGTH_SHORT).show()
        Thread {
            try {
                val py = OpenFlashApplication.python(activity).getModule("mobile_studio_api")
                val json = py.callAttr("update_download_core_json", activity.filesDir.absolutePath, coreVersion).toString()
                val d = JSONObject(json)
                if (!d.optBoolean("ok", false)) throw RuntimeException(d.optString("error", "下载失败"))
                val path = d.optString("path")
                activity.runOnUiThread {
                    try {
                        installApk(activity, File(path))
                    } catch (e: Throwable) {
                        Toast.makeText(activity, "安装引导失败: ${e.message}", Toast.LENGTH_LONG).show()
                    }
                }
            } catch (e: Throwable) {
                activity.runOnUiThread {
                    Toast.makeText(activity, "更新失败: ${e.message}", Toast.LENGTH_LONG).show()
                }
            }
        }.start()
    }

    private fun installApk(activity: Activity, file: File) {
        if (!file.isFile) throw RuntimeException("安装包不存在")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !activity.packageManager.canRequestPackageInstalls()) {
            val intent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${activity.packageName}"))
            activity.startActivity(intent)
            Toast.makeText(activity, "请允许本应用安装未知应用，然后重新打开 App 更新", Toast.LENGTH_LONG).show()
            return
        }
        val uri = FileProvider.getUriForFile(activity, "${activity.packageName}.fileprovider", file)
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        activity.startActivity(intent)
    }
}
