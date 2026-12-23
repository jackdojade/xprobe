/*
 * Engineered by Viktar Hryhoryeu (with Google Gemini)
 * © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
 *
 * Hardened native macOS WKWebView shell for xprobe (SCH-PCB Viewer).
 *
 * Security & isolation architecture:
 *  - Loads bundled viewer/index.html using directory-scoped file:// access
 *    (loadFileURL:allowingReadAccessToURL:) without allowFileAccessFromFileURLs
 *    or allowUniversalAccessFromFileURLs, preserving isSecureContext for Live AR
 *    camera capture on macOS 11+.
 *  - Compiles and installs a WKContentRuleList blocking all http, https, ws,
 *    wss, and ftp subresources/requests before loading the viewer page.
 *  - Enforces WKNavigationDelegate policy allowing only symlink-resolved file://
 *    URLs inside Contents/Resources/viewer/ and cancelling all other navigations.
 *  - Routes external http, https, and mailto links (both user-activated links
 *    and target="_blank" requests via WKUIDelegate) to NSWorkspace.
 */

#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>

static NSString *const kContentRuleListIdentifier = @"top.jackdojade.xprobe.block-network";
static NSString *const kMainWindowAutosaveName = @"SCHPCBViewerMainWindow";
static NSString *const kFallbackAppName = @"SCH-PCB Viewer";

static NSString *const kNetworkBlockRulesJSON =
    @"["
    @"  {\"trigger\": {\"url-filter\": \"^https?://\"}, \"action\": {\"type\": \"block\"}},"
    @"  {\"trigger\": {\"url-filter\": \"^wss?://\"}, \"action\": {\"type\": \"block\"}},"
    @"  {\"trigger\": {\"url-filter\": \"^ftp://\"}, \"action\": {\"type\": \"block\"}}"
    @"]";

@interface AppDelegate : NSObject <NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate>
@property (nonatomic, strong) NSWindow *window;
@property (nonatomic, strong) WKWebView *webView;
@property (nonatomic, copy) NSString *viewerDirPath;
@property (nonatomic, copy) NSString *viewerDirPrefix;
@end

@implementation AppDelegate

- (NSString *)displayAppName {
    NSString *name = [[NSBundle mainBundle] objectForInfoDictionaryKey:@"CFBundleDisplayName"];
    if (![name isKindOfClass:[NSString class]] || name.length == 0) {
        name = [[NSBundle mainBundle] objectForInfoDictionaryKey:@"CFBundleName"];
    }
    if (![name isKindOfClass:[NSString class]] || name.length == 0) {
        return kFallbackAppName;
    }
    return name;
}

- (BOOL)isAllowedLocalViewerURL:(NSURL *)url {
    if (url == nil || !url.isFileURL || self.viewerDirPath.length == 0) {
        return NO;
    }
    NSURL *resolved = [[url URLByResolvingSymlinksInPath] URLByStandardizingPath];
    NSString *candidatePath = resolved.path;
    if (candidatePath.length == 0) {
        return NO;
    }
    if ([candidatePath isEqualToString:self.viewerDirPath]) {
        return YES;
    }
    return [candidatePath hasPrefix:self.viewerDirPrefix];
}

- (BOOL)isAllowedExternalURL:(NSURL *)url {
    if (url == nil) {
        return NO;
    }
    NSString *scheme = url.scheme.lowercaseString;
    if ([scheme isEqualToString:@"http"] || [scheme isEqualToString:@"https"]) {
        return url.host.length > 0;
    }
    if ([scheme isEqualToString:@"mailto"]) {
        return YES;
    }
    return NO;
}

- (void)openExternalURLIfAllowed:(NSURL *)url {
    if ([self isAllowedExternalURL:url]) {
        [[NSWorkspace sharedWorkspace] openURL:url];
    }
}

- (void)setupMainMenu {
    NSMenu *mainMenu = [[NSMenu alloc] initWithTitle:@""];

    // Application menu
    NSMenuItem *appMenuItem = [[NSMenuItem alloc] initWithTitle:@"" action:nil keyEquivalent:@""];
    [mainMenu addItem:appMenuItem];
    NSMenu *appMenu = [[NSMenu alloc] initWithTitle:kFallbackAppName];
    [appMenu addItemWithTitle:@"About SCH-PCB Viewer"
                       action:@selector(orderFrontStandardAboutPanel:)
                keyEquivalent:@""];
    [appMenu addItem:[NSMenuItem separatorItem]];
    [appMenu addItemWithTitle:@"Hide SCH-PCB Viewer"
                       action:@selector(hide:)
                keyEquivalent:@"h"];
    NSMenuItem *hideOthers = [appMenu addItemWithTitle:@"Hide Others"
                                                action:@selector(hideOtherApplications:)
                                         keyEquivalent:@"h"];
    hideOthers.keyEquivalentModifierMask = NSEventModifierFlagCommand | NSEventModifierFlagOption;
    [appMenu addItemWithTitle:@"Show All"
                       action:@selector(unhideAllApplications:)
                keyEquivalent:@""];
    [appMenu addItem:[NSMenuItem separatorItem]];
    [appMenu addItemWithTitle:@"Quit SCH-PCB Viewer"
                       action:@selector(terminate:)
                keyEquivalent:@"q"];
    appMenuItem.submenu = appMenu;

    // Edit menu (enables Cmd+C/V/X/A/Z inside WKWebView inputs)
    NSMenuItem *editMenuItem = [[NSMenuItem alloc] initWithTitle:@"" action:nil keyEquivalent:@""];
    [mainMenu addItem:editMenuItem];
    NSMenu *editMenu = [[NSMenu alloc] initWithTitle:@"Edit"];
    [editMenu addItemWithTitle:@"Undo" action:@selector(undo:) keyEquivalent:@"z"];
    [editMenu addItemWithTitle:@"Redo" action:@selector(redo:) keyEquivalent:@"Z"];
    [editMenu addItem:[NSMenuItem separatorItem]];
    [editMenu addItemWithTitle:@"Cut" action:@selector(cut:) keyEquivalent:@"x"];
    [editMenu addItemWithTitle:@"Copy" action:@selector(copy:) keyEquivalent:@"c"];
    [editMenu addItemWithTitle:@"Paste" action:@selector(paste:) keyEquivalent:@"v"];
    [editMenu addItemWithTitle:@"Select All" action:@selector(selectAll:) keyEquivalent:@"a"];
    editMenuItem.submenu = editMenu;

    // Window menu
    NSMenuItem *windowMenuItem = [[NSMenuItem alloc] initWithTitle:@"" action:nil keyEquivalent:@""];
    [mainMenu addItem:windowMenuItem];
    NSMenu *windowMenu = [[NSMenu alloc] initWithTitle:@"Window"];
    [windowMenu addItemWithTitle:@"Minimize" action:@selector(performMiniaturize:) keyEquivalent:@"m"];
    [windowMenu addItemWithTitle:@"Zoom" action:@selector(performZoom:) keyEquivalent:@""];
    [windowMenu addItem:[NSMenuItem separatorItem]];
    [windowMenu addItemWithTitle:@"Close Window" action:@selector(performClose:) keyEquivalent:@"w"];
    windowMenuItem.submenu = windowMenu;

    [NSApp setMainMenu:mainMenu];
    [NSApp setWindowsMenu:windowMenu];
}

- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    (void)notification;

    [self setupMainMenu];

    NSBundle *bundle = [NSBundle mainBundle];
    NSString *iconPath = [bundle pathForResource:@"AppIcon" ofType:@"icns"];
    if (iconPath.length > 0) {
        NSImage *icon = [[NSImage alloc] initWithContentsOfFile:iconPath];
        if (icon != nil) {
            [NSApp setApplicationIconImage:icon];
        }
    }

    NSString *resourcesPath = bundle.resourcePath;
    NSURL *rawViewerDirURL = [NSURL fileURLWithPath:[resourcesPath stringByAppendingPathComponent:@"viewer"]
                                        isDirectory:YES];
    NSURL *resolvedViewerDirURL = [[rawViewerDirURL URLByResolvingSymlinksInPath] URLByStandardizingPath];
    self.viewerDirPath = resolvedViewerDirURL.path;
    self.viewerDirPrefix = [self.viewerDirPath hasSuffix:@"/"]
        ? self.viewerDirPath
        : [self.viewerDirPath stringByAppendingString:@"/"];

    NSURL *indexURL = [resolvedViewerDirURL URLByAppendingPathComponent:@"index.html" isDirectory:NO];

    NSRect visibleFrame = NSScreen.mainScreen ? NSScreen.mainScreen.visibleFrame : NSMakeRect(0, 0, 1440, 900);
    CGFloat width = MIN(1440.0, MAX(960.0, visibleFrame.size.width * 0.88));
    CGFloat height = MIN(920.0, MAX(640.0, visibleFrame.size.height * 0.88));
    CGFloat originX = visibleFrame.origin.x + (visibleFrame.size.width - width) * 0.5;
    CGFloat originY = visibleFrame.origin.y + (visibleFrame.size.height - height) * 0.5;
    NSRect initialFrame = NSMakeRect(originX, originY, width, height);

    NSWindowStyleMask styleMask =
        NSWindowStyleMaskTitled |
        NSWindowStyleMaskClosable |
        NSWindowStyleMaskMiniaturizable |
        NSWindowStyleMaskResizable;

    self.window = [[NSWindow alloc] initWithContentRect:initialFrame
                                              styleMask:styleMask
                                                backing:NSBackingStoreBuffered
                                                  defer:NO];
    self.window.title = [self displayAppName];
    self.window.backgroundColor = [NSColor colorWithSRGBRed:(0x13 / 255.0)
                                                      green:(0x13 / 255.0)
                                                       blue:(0x14 / 255.0)
                                                      alpha:1.0];
    self.window.minSize = NSMakeSize(720.0, 520.0);
    [self.window setFrameAutosaveName:kMainWindowAutosaveName];

    WKWebViewConfiguration *config = [[WKWebViewConfiguration alloc] init];
    config.websiteDataStore = [WKWebsiteDataStore defaultDataStore];
    config.preferences.javaScriptCanOpenWindowsAutomatically = NO;

    WKUserContentController *contentController = [[WKUserContentController alloc] init];
    WKUserScript *desktopFlagScript =
        [[WKUserScript alloc] initWithSource:@"window.__SCH_PCB_DESKTOP_APP__ = true;"
                               injectionTime:WKUserScriptInjectionTimeAtDocumentStart
                            forMainFrameOnly:YES];
    [contentController addUserScript:desktopFlagScript];
    config.userContentController = contentController;

    self.webView = [[WKWebView alloc] initWithFrame:self.window.contentView.bounds configuration:config];
    self.webView.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    self.webView.navigationDelegate = self;
    self.webView.UIDelegate = self;
    [self.webView setValue:@NO forKey:@"drawsBackground"];

    self.window.contentView = self.webView;
    [self.window makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];

    __weak typeof(self) weakSelf = self;
    [[WKContentRuleListStore defaultStore]
        compileContentRuleListForIdentifier:kContentRuleListIdentifier
                     encodedContentRuleList:kNetworkBlockRulesJSON
                          completionHandler:^(WKContentRuleList *ruleList, NSError *error) {
        __strong typeof(weakSelf) strongSelf = weakSelf;
        if (strongSelf == nil) {
            return;
        }
        if (ruleList != nil && error == nil) {
            [strongSelf.webView.configuration.userContentController addContentRuleList:ruleList];
        } else {
            NSLog(@"xprobe: failed to compile WKContentRuleList: %@", error);
        }
        [strongSelf.webView loadFileURL:indexURL allowingReadAccessToURL:resolvedViewerDirURL];
    }];
}

- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)sender {
    (void)sender;
    return YES;
}

#pragma mark - WKNavigationDelegate

- (void)webView:(WKWebView *)webView
    decidePolicyForNavigationAction:(WKNavigationAction *)navigationAction
                    decisionHandler:(void (^)(WKNavigationActionPolicy))decisionHandler {
    (void)webView;
    NSURL *url = navigationAction.request.URL;

    if ([self isAllowedLocalViewerURL:url]) {
        decisionHandler(WKNavigationActionPolicyAllow);
        return;
    }

    if (navigationAction.navigationType == WKNavigationTypeLinkActivated) {
        [self openExternalURLIfAllowed:url];
    }

    decisionHandler(WKNavigationActionPolicyCancel);
}

#pragma mark - WKUIDelegate

- (WKWebView *)webView:(WKWebView *)webView
    createWebViewWithConfiguration:(WKWebViewConfiguration *)configuration
               forNavigationAction:(WKNavigationAction *)navigationAction
                    windowFeatures:(WKWindowFeatures *)windowFeatures {
    (void)webView;
    (void)configuration;
    (void)windowFeatures;
    [self openExternalURLIfAllowed:navigationAction.request.URL];
    return nil;
}

- (void)webView:(WKWebView *)webView
    runJavaScriptAlertPanelWithMessage:(NSString *)message
                      initiatedByFrame:(WKFrameInfo *)frame
                     completionHandler:(void (^)(void))completionHandler {
    (void)webView;
    (void)frame;
    NSAlert *alert = [[NSAlert alloc] init];
    alert.messageText = [self displayAppName];
    alert.informativeText = message ?: @"";
    [alert addButtonWithTitle:@"OK"];
    if (self.window != nil) {
        [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse returnCode) {
            (void)returnCode;
            completionHandler();
        }];
    } else {
        [alert runModal];
        completionHandler();
    }
}

- (void)webView:(WKWebView *)webView
    runJavaScriptConfirmPanelWithMessage:(NSString *)message
                        initiatedByFrame:(WKFrameInfo *)frame
                       completionHandler:(void (^)(BOOL))completionHandler {
    (void)webView;
    (void)frame;
    NSAlert *alert = [[NSAlert alloc] init];
    alert.messageText = [self displayAppName];
    alert.informativeText = message ?: @"";
    [alert addButtonWithTitle:@"OK"];
    [alert addButtonWithTitle:@"Cancel"];
    if (self.window != nil) {
        [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse returnCode) {
            completionHandler(returnCode == NSAlertFirstButtonReturn);
        }];
    } else {
        NSModalResponse response = [alert runModal];
        completionHandler(response == NSAlertFirstButtonReturn);
    }
}

- (void)webView:(WKWebView *)webView
    runOpenPanelWithParameters:(WKOpenPanelParameters *)parameters
              initiatedByFrame:(WKFrameInfo *)frame
             completionHandler:(void (^)(NSArray<NSURL *> * _Nullable))completionHandler {
    (void)webView;
    (void)frame;
    NSOpenPanel *panel = [NSOpenPanel openPanel];
    panel.canChooseFiles = YES;
    panel.canChooseDirectories = parameters.allowsDirectories;
    panel.allowsMultipleSelection = parameters.allowsMultipleSelection;

    if (self.window != nil) {
        [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse result) {
            completionHandler(result == NSModalResponseOK ? panel.URLs : nil);
        }];
    } else {
        NSModalResponse result = [panel runModal];
        completionHandler(result == NSModalResponseOK ? panel.URLs : nil);
    }
}

#if defined(__MAC_12_0) && __MAC_OS_X_VERSION_MAX_ALLOWED >= __MAC_12_0
- (void)webView:(WKWebView *)webView
    requestMediaCapturePermissionForOrigin:(WKSecurityOrigin *)origin
                          initiatedByFrame:(WKFrameInfo *)frame
                                      type:(WKMediaCaptureType)type
                           decisionHandler:(void (^)(WKPermissionDecision))decisionHandler API_AVAILABLE(macos(12.0)) {
    (void)webView;
    BOOL isTrustedOrigin = [origin.protocol.lowercaseString isEqualToString:@"file"] &&
                           [self isAllowedLocalViewerURL:frame.request.URL];
    if (isTrustedOrigin && type == WKMediaCaptureTypeCamera) {
        decisionHandler(WKPermissionDecisionPrompt);
    } else {
        decisionHandler(WKPermissionDecisionDeny);
    }
}
#endif

@end

int main(int argc, const char *argv[]) {
    (void)argc;
    (void)argv;
    @autoreleasepool {
        NSApplication *app = [NSApplication sharedApplication];
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        AppDelegate *delegate = [[AppDelegate alloc] init];
        app.delegate = delegate;
        [app run];
    }
    return 0;
}
