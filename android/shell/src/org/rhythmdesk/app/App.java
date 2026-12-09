package org.rhythmdesk.app;

import android.app.Activity;
import android.app.Application;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebView;

import java.util.Collections;
import java.util.Set;
import java.util.WeakHashMap;

/**
 * 1.74: lets the editor page share a score with other apps (see Share).
 *
 * The editor activity (Main, in classes.dex) is not changed. As soon as Main has built its WebView, this
 * Application adds the JavaScript interface rhythmDeskShare to it. That happens before the editor page has
 * been loaded into the WebView (right after Main.onCreate on Android 10+, in onStart on Android 8 and 9, both
 * in the same main-thread step as onCreate), so the page finds the interface when it starts. If it is ever
 * missing, the page saves the file instead, as before 1.74.
 */
public final class App extends Application {
    static final String MAIN = "org.rhythmdesk.app.Main";

    private final Set<WebView> attached = Collections.newSetFromMap(new WeakHashMap<WebView, Boolean>());

    @Override
    public void onCreate() {
        super.onCreate();
        registerActivityLifecycleCallbacks(new Hook());
    }

    void attach(Activity activity) {
        if (!MAIN.equals(activity.getClass().getName()) || activity.getWindow() == null) return;
        WebView view = find(activity.getWindow().getDecorView());
        if (view == null || !attached.add(view)) return;
        view.addJavascriptInterface(new Share(activity), Share.NAME);
    }

    /** The first WebView in a view tree (Main has one, below its title bar). */
    static WebView find(View view) {
        if (view instanceof WebView) return (WebView) view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                WebView found = find(group.getChildAt(i));
                if (found != null) return found;
            }
        }
        return null;
    }

    private final class Hook implements ActivityLifecycleCallbacks {
        @Override
        public void onActivityPostCreated(Activity activity, Bundle state) {   // Android 10 and later
            attach(activity);
        }

        @Override
        public void onActivityStarted(Activity activity) {                     // Android 8 and 9
            attach(activity);
        }

        @Override
        public void onActivityCreated(Activity activity, Bundle state) {
        }

        @Override
        public void onActivityResumed(Activity activity) {
        }

        @Override
        public void onActivityPaused(Activity activity) {
        }

        @Override
        public void onActivityStopped(Activity activity) {
        }

        @Override
        public void onActivitySaveInstanceState(Activity activity, Bundle state) {
        }

        @Override
        public void onActivityDestroyed(Activity activity) {
        }
    }
}
