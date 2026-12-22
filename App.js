import React, { useEffect, useRef } from "react";
import {
  ActivityIndicator,
  BackHandler,
  Platform,
  StatusBar,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { WebView } from "react-native-webview";

const WALLET_URL = "https://dark-flower-b156.raoa42691.workers.dev/";

export default function App() {
  const webViewRef = useRef(null);

  useEffect(() => {
    if (Platform.OS !== "android") return undefined;

    const subscription = BackHandler.addEventListener(
      "hardwareBackPress",
      () => {
        if (webViewRef.current) {
          webViewRef.current.goBack();
          return true;
        }
        return false;
      }
    );

    return () => subscription.remove();
  }, []);

  return (
    <View style={styles.container}>
      <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />
      <WebView
        ref={webViewRef}
        source={{ uri: WALLET_URL }}
        style={styles.webview}
        javaScriptEnabled
        domStorageEnabled
        sharedCookiesEnabled
        thirdPartyCookiesEnabled
        allowsBackForwardNavigationGestures
        setSupportMultipleWindows={false}
        startInLoadingState
        renderLoading={() => (
          <View style={styles.message}>
            <ActivityIndicator size="large" color="#1769aa" />
            <Text style={styles.text}>Wallet is loading…</Text>
          </View>
        )}
        renderError={() => (
          <View style={styles.message}>
            <Text style={styles.errorTitle}>Connection problem</Text>
            <Text style={styles.text}>Please check your internet connection and try again.</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#ffffff" },
  webview: { flex: 1, backgroundColor: "#ffffff" },
  message: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    backgroundColor: "#ffffff",
  },
  text: { marginTop: 12, color: "#333333", textAlign: "center" },
  errorTitle: { fontSize: 18, fontWeight: "600", color: "#222222" },
});
