#include "mainui.hpp"
#include "player_diagnostics.hpp"
#ifdef VLC_PLAYER_DIAGNOSTICS
#include <QNetworkProxy>
#endif

#include <cassert>

#include "maininterface/navigationmodel.hpp"

#include "medialibrary/medialib.hpp"
#include "medialibrary/mlqmltypes.hpp"
#include "medialibrary/mlcustomcover.hpp"
#include "medialibrary/mlalbummodel.hpp"
#include "medialibrary/mlartistmodel.hpp"
#include "medialibrary/mlaudiomodel.hpp"
#include "medialibrary/mlgenremodel.hpp"
#include "medialibrary/mlurlmodel.hpp"
#include "medialibrary/mlmediamodel.hpp"
#include "medialibrary/mlvideomodel.hpp"
#include "medialibrary/mlrecentmediamodel.hpp"
#include "medialibrary/mlrecentvideomodel.hpp"
#include "medialibrary/mlfoldersmodel.hpp"
#include "medialibrary/mlvideogroupsmodel.hpp"
#include "medialibrary/mlvideofoldersmodel.hpp"
#include "medialibrary/mlplaylistlistmodel.hpp"
#include "medialibrary/mlplaylistmodel.hpp"
#include "medialibrary/mlplaylist.hpp"
#include "medialibrary/mlbookmarkmodel.hpp"

#include "player/player_controller.hpp"
#include "player/player_media_tools.hpp"
#include "player/subtitle_search.hpp"
#include "player/player_media_analysis.hpp"
#include "player/player_controlbar_model.hpp"
#include "player/control_list_model.hpp"
#include "player/control_list_filter.hpp"
#include "player/delay_estimator.hpp"

#include "dialogs/toolbar/controlbar_profile_model.hpp"
#include "dialogs/toolbar/controlbar_profile.hpp"

#include "playlist/playlist_model.hpp"
#include "playlist/playlist_controller.hpp"

#include "util/csdmenu.hpp"
#include "util/item_key_event_filter.hpp"
#include "util/imageluminanceextractor.hpp"
#include "util/keyhelper.hpp"
#include "style/systempalette.hpp"
#include "style/vlcicons.hpp"
#include "util/navigation_history.hpp"
#include "util/flickable_scroll_handler.hpp"
#include "util/kirigamiwheelhandler.hpp"
#include "util/color_svg_image_provider.hpp"
#include "util/effects_image_provider.hpp"
#include "util/vlcaccess_image_provider.hpp"
#include "util/csdbuttonmodel.hpp"
#include "util/vlctick.hpp"
#include "util/list_selection_model.hpp"
#include "util/ui_notifier.hpp"
#include "util/textureproviderobserver.hpp"
#include "util/textureproviderindirection.hpp"
#include "util/sgmanipulator.hpp"
#include "util/pointingtooltipattached.hpp"
#include "util/accessible_compat_attached.hpp"
#ifdef QT_QUICK_PRIVATE
#include "widgets/native/shadereffectext.hpp"
#else
#warning "Qt Quick private headers are not available, batch rendering will not be applicable in some cases."
#endif

#include "dialogs/help/aboutmodel.hpp"
#include "dialogs/dialogs_provider.hpp"
#include "dialogs/dialogs/dialogmodel.hpp"
#ifdef UPDATE_CHECK
#include "dialogs/help/help.hpp" // UpdateModel
#endif
#include "util/vlchotkeyconverter.hpp"

#include "network/networkmediamodel.hpp"
#include "network/networkdevicemodel.hpp"
#include "network/networksourcesmodel.hpp"
#include "network/addonsmodel.hpp"
#include "network/standardpathmodel.hpp"

#include "menus/qml_menu_wrapper.hpp"

#include "widgets/native/csdthemeimage.hpp"
#include "widgets/native/navigation_attached.hpp"
#include "widgets/native/viewblockingrectangle.hpp"
#if QT_VERSION < QT_VERSION_CHECK(6, 4, 0)
#include "widgets/native/doubleclickignoringitem.hpp"
#else
// QQuickItem already ignores double click, starting
// with Qt 6.4.0:
#define DoubleClickIgnoringItem QQuickItem
#endif
#include "widgets/native/roundedcornermask.hpp"
#include "widgets/native/fadingedgemask.hpp"

#include "videosurface.hpp"
#include "mainctx.hpp"
#ifdef _WIN32
#include "mainctx_win32.hpp"
#endif
#include "mainctx_submodels.hpp"

static bool g_qmlTypesAreRegistered = false;
static bool g_qmlTypesClearPending = false;

using  namespace vlc::playlist;

MainUI::MainUI(qt_intf_t *p_intf, MainCtx *mainCtx, QWindow* interfaceWindow,  QObject *parent)
    : QObject(parent)
    , m_intf(p_intf)
    , m_mainCtx(mainCtx)
    , m_interfaceWindow(interfaceWindow)
{
    assert(m_intf);
    assert(m_mainCtx);
    assert(m_interfaceWindow);

#ifdef VLC_PLAYER_DIAGNOSTICS
    if (!qEnvironmentVariableIsEmpty("VLC_PLAYER_DIAGNOSTICS_DIR"))
    {
#ifdef _WIN32
        // Set this before QML creation, which can call native configuration
        // code. A failed assertion must exit this test, not hide in a modal
        // CRT dialog on its inactive desktop before diagnostics can attach.
        _set_error_mode(_OUT_TO_STDERR);
#endif
        QCoreApplication::setAttribute(Qt::AA_DontUseNativeDialogs, true);
        const int proxyPort = qEnvironmentVariableIntValue("VLC_PLAYER_DIAGNOSTICS_PROXY_PORT");
        if (proxyPort > 0 && proxyPort <= 65535
            && qEnvironmentVariable("VLC_PLAYER_DIAGNOSTICS_TOKEN").size() >= 32)
            QNetworkProxy::setApplicationProxy(QNetworkProxy(QNetworkProxy::HttpProxy,
                QStringLiteral("127.0.0.1"), quint16(proxyPort)));
    }
#endif

    registerQMLTypes();

    // FIXME: Since Qt 6.6, Qt follows a different approach for scrolling. This new approach has
    //        caused a lot of frustration (QTBUG-116388, QTBUG-129948, QTBUG-120038). However,
    //        the previous scrolling behavior was not perfect either, so we have not been opting
    //        in to use the previous behavior. That being said, the new approach broke scrolling
    //        with views that has sections completely, so we don't have any option besides using
    //        the previous scrolling implementation. The new approach (b1766d9), `Flickable:
    //        Proportional wheel scrolling if deceleration is large` tells that the previous
    //        deceleration value was 5000. In this case, we use 10000 instead to not make scrolling
    //        as loose as it was before (which was apparently the main reason of coming up with the
    //        new approach). Setting this environment variable to any value lower than 15000
    //        reportedly (and evidently) brings back the old behavior, and does not continue
    //        using the new approach with the deceleration set (which is what we want to fix
    //        scrolling when there are sections).
    if constexpr (QT_VERSION >= QT_VERSION_CHECK(6, 6, 0))
    {
        const auto envFlickableWheelDeceleration = "QT_QUICK_FLICKABLE_WHEEL_DECELERATION";
        if (qEnvironmentVariableIsEmpty(envFlickableWheelDeceleration))
            qputenv(envFlickableWheelDeceleration, QByteArrayLiteral("10000"));
    }
}

MainUI::~MainUI()
{
    if (!m_engineBound)
    {
        // If the global engine is dead, we assume no other QML engine exists hence can clear the
        // types. Note that there may be multiple QML engines co-existing, but the global engine
        // is expected to outlive the others.
        clearQMLTypes();
    }
    else
    {
        // The engine is still alive, the types can't be cleared yet
        // Qt 6.8 still references theses types when destroying the QQmlEngine (after the QObject::destroyed signal)
        // we can clear them manually in qt.cpp after the compositor (and the engine) is destroyed
        g_qmlTypesClearPending = true;
    }
}

bool MainUI::setup(QQmlEngine* engine)
{
    m_engineBound = engine;
    if (m_playerMediaAnalysis)
        engine->addImageProvider(QStringLiteral("redesignPreview"), new PlayerPreviewProvider(m_playerMediaAnalysis->previewImage()));
#ifdef VLC_PLAYER_DIAGNOSTICS
    if (!qEnvironmentVariableIsEmpty("VLC_PLAYER_DIAGNOSTICS_DIR"))
        engine->rootContext()->setContextProperty(QStringLiteral("vlcPlayerDiagnosticSession"), true);
#endif

    if (m_mainCtx->hasMediaLibrary())
    {
        engine->addImageProvider(MLCustomCover::providerId, new MLCustomCover(m_mainCtx->getMediaLibrary()));
    }

#if QT_VERSION < QT_VERSION_CHECK(6, 5, 0)
    engine->addImportPath(":/qt/qml");
#endif

    engine->addImageProvider(EffectsImageProvider::providerId, new EffectsImageProvider());
    engine->addImageProvider(SVGColorImageImageProvider::providerId, new SVGColorImageImageProvider());
    engine->addImageProvider(VLCAccessImageProvider::providerId, new VLCAccessImageProvider());

    m_component  = new QQmlComponent(engine, QStringLiteral("qrc:/qt/qml/VLC/MainInterface/MainInterface.qml"), QQmlComponent::PreferSynchronous, engine);
    if (m_component->isLoading())
    {
        msg_Warn(m_intf, "component is still loading");
    }

    if (m_component->isError())
    {
        for(auto& error: m_component->errors())
            msg_Err(m_intf, "qml loading %s %s:%u", qtu(error.description()), qtu(error.url().toString()), error.line());
#ifdef QT_STATIC
            assert( !"Missing qml modules from qt contribs." );
#else
            msg_Err( m_intf, "Install missing modules using your packaging tool" );
#endif
        return false;
    }
    return true;
}

QQuickItem* MainUI::createRootItem()
{
    if (m_rootItem)
        return m_rootItem;

    assert(m_component);

    QObject* rootObject = m_component->create();

    if (m_component->isError())
    {
        for(auto& error: m_component->errors())
            msg_Err(m_intf, "qml loading %s %s:%u", qtu(error.description()), qtu(error.url().toString()), error.line());
        goto end;
    }

    if (rootObject == nullptr)
    {
        msg_Err(m_intf, "unable to create main interface, no root item");
        goto end;
    }
    m_rootItem = qobject_cast<QQuickItem*>(rootObject);
    if (!m_rootItem)
    {
        msg_Err(m_intf, "unexpected type of qml root item");
        goto end;
    }
    msg_Dbg(m_intf, "startup phase=qml-root-ready");
#ifdef VLC_PLAYER_DIAGNOSTICS
    PlayerDiagnostics::attach(m_rootItem, m_engineBound, m_intf->p_mainPlayerController);
#endif

end:
    delete m_component; // No need to have the component around anymore.
    return m_rootItem;
}

void MainUI::registerQMLTypes()
{
    // types of a previous instance whose engine is now destroyed
    clearPendingQMLTypes();
    assert(!g_qmlTypesAreRegistered);

    {
        const char* uri = "VLC.MainInterface";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.MainInterface
        assert(MainCtx::getInstance());
        qmlRegisterTypesAndRevisions<MainCtx>(uri, versionMajor);
#ifdef _WIN32
        assert(dynamic_cast<MainCtxWin32*>(m_mainCtx));
        qmlRegisterAnonymousType<MainCtxWin32>(uri, versionMajor);
#endif
        qmlRegisterTypesAndRevisions<SearchCtx>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<SortCtx>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<SidePanelCtx>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<UINotifier>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<NavigationHistory>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<VideoSurface>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<BaseModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<VLCVarChoiceModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<CSDButton>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<CSDButtonModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<CSDMenu>( uri, versionMajor);
        qmlRegisterTypesAndRevisions<NavigationAttached>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<AboutModel>( uri, versionMajor );
#ifdef UPDATE_CHECK
        qmlRegisterTypesAndRevisions<UpdateModel>( uri, versionMajor );
#endif

        qmlRegisterTypesAndRevisions<NavigationModel>( uri, versionMajor);
        qmlRegisterTypesAndRevisions<NavigationBarContextMenu>( uri, versionMajor );

        // Foreign types:
        qmlRegisterTypesAndRevisions<vlc::QAbstractProxyModelForeign>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<vlc::QWindowForeign>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<vlc::QScreenForeign>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<vlc::QSortFilterProxyModelForeign>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<vlc::QMessageBoxForeign>( uri, versionMajor );
#if QT_VERSION < QT_VERSION_CHECK(6, 5, 0)
        qmlRegisterTypesAndRevisions<vlc::QAbstractItemModelForeign>(uri, versionMajor); // Qt >= 6.5.0, import `QtQml.Models`.
#endif

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Dialogs";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Dialogs
        qmlRegisterTypesAndRevisions<VLCDialog>( uri, versionMajor );
        assert(VLCDialogModel::getInstance());
        qmlRegisterTypesAndRevisions<VLCDialogModel>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<DialogId>( uri, versionMajor );
        assert(DialogsProvider::getInstance());
        qmlRegisterTypesAndRevisions<DialogsProvider>(uri, versionMajor);
        assert(DialogErrorModel::getInstance());
        qmlRegisterTypesAndRevisions<DialogErrorModel>(uri, versionMajor);

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Menus";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Menus
        qmlRegisterTypesAndRevisions<StringListMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SortMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SortMenuVideo>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SortMenuAlbums>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlGlobalMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlMenuBar>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Player";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Player
        qmlRegisterType<PlayerAnalysisStrip>(uri, versionMajor, versionMinor, "PlayerAnalysisStrip");
        qmlRegisterUncreatableType<PlayerAudioVisualizer>(uri, versionMajor, versionMinor, "PlayerAudioVisualizer", "Audio visualization belongs to MediaAnalysis");
        qmlRegisterTypesAndRevisions<TrackListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<TitleListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ChapterListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ProgramListModel>( uri, versionMajor );
        assert(MainPlayerController::getInstance());
        qmlRegisterTypesAndRevisions<PlayerController>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<MainPlayerController>(uri, versionMajor);
        auto *mediaTools = m_intf->p_mainPlayerController->findChild<PlayerMediaTools *>(QStringLiteral("redesignMediaTools"), Qt::FindDirectChildrenOnly);
        if (!mediaTools) { mediaTools = new PlayerMediaTools(m_intf, m_intf->p_mainPlayerController); mediaTools->setObjectName(QStringLiteral("redesignMediaTools")); }
        qmlRegisterSingletonInstance<PlayerMediaTools>(uri, versionMajor, versionMinor, "MediaTools", mediaTools);
        auto *search = mediaTools->findChild<SubtitleSearch *>(QStringLiteral("redesignSubtitleSearch"), Qt::FindDirectChildrenOnly);
        if (!search) { search = new SubtitleSearch(m_intf->p_mainPlayerController, mediaTools); search->setObjectName(QStringLiteral("redesignSubtitleSearch")); }
        qmlRegisterSingletonInstance<SubtitleSearch>(uri, versionMajor, versionMinor, "RemoteSubtitles", search);
        m_playerMediaAnalysis = mediaTools->findChild<PlayerMediaAnalysis *>(QStringLiteral("redesignMediaAnalysis"), Qt::FindDirectChildrenOnly);
        if (!m_playerMediaAnalysis) { m_playerMediaAnalysis = new PlayerMediaAnalysis(m_intf, m_intf->p_mainPlayerController, mediaTools); m_playerMediaAnalysis->setObjectName(QStringLiteral("redesignMediaAnalysis")); }
        qmlRegisterSingletonInstance<PlayerMediaAnalysis>(uri, versionMajor, versionMinor, "MediaAnalysis", m_playerMediaAnalysis);
        qmlRegisterTypesAndRevisions<TimedText>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<PlayerHighResolutionTimeUpdater>( uri, versionMajor );
        qmlRegisterNamespaceAndRevisions(&VLCTickForeign::staticMetaObject, uri, versionMajor);
        qmlRegisterTypesAndRevisions<VLCDuration>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<VLCTime>(uri, versionMajor);

        qmlRegisterTypesAndRevisions<QmlBookmarkMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlProgramMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlRendererMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlSubtitleMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlAudioMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<QmlAudioContextMenu>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.PlayerControls";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.PlayerControls
        qmlRegisterTypesAndRevisions<ControlbarProfileModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ControlbarProfile>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<PlayerControlbarModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ControlListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ControlListFilter>( uri, versionMajor );


        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Playlist";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Playlist
        qmlRegisterTypesAndRevisions<PlaylistItem>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<PlaylistListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<PlaylistContextMenu>( uri, versionMajor );

        assert(MainPlaylistController::getInstance());
        qmlRegisterTypesAndRevisions<PlaylistController>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<MainPlaylistController>(uri, versionMajor);

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Network";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Network
        qmlRegisterTypesAndRevisions<NetworkMediaModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<NetworkDeviceModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<NetworkSourcesModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<AddonsModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<StandardPathModel>( uri, versionMajor );

        qmlRegisterTypesAndRevisions<MLFoldersBaseModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLFoldersModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLBannedFoldersModel>( uri, versionMajor );

        qmlRegisterTypesAndRevisions<NetworkMediaContextMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<NetworkDeviceContextMenu>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Style";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Style
        qmlRegisterTypesAndRevisions<ColorSchemeModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ColorContext>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ColorProperty>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SystemPalette>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<VLCIcons>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Util";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Util
        qmlRegisterTypesAndRevisions<QmlKeyHelper>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<Effects>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<SVGColorImageBuilder>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SVGColorImage>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<VLCAccessImage>(uri, versionMajor);
        qmlRegisterTypesAndRevisions<DelayEstimator>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<WheelToVLCConverter>( uri, versionMajor );

        qmlRegisterTypesAndRevisions<ImageLuminanceExtractor>( uri, versionMajor );

        qmlRegisterTypesAndRevisions<ItemKeyEventFilter>( uri, versionMajor );

        // WARNING: This type is deprecated, do not use it.
        qmlRegisterTypesAndRevisions<FlickableScrollHandler>( uri, versionMajor );

        {
            if (var_InheritBool(m_intf, "qt-use-scroll-handler")) {
                qmlRegisterTypesAndRevisions<Kirigami::WheelHandler>( uri, versionMajor );
            } else {
                qmlRegisterType<DummyFlickableScrollHandler>(uri, versionMajor, versionMinor, "FlickableScrollHandler");
            }
        }

        qmlRegisterTypesAndRevisions<ListSelectionModel>( uri, versionMajor );
        qmlRegisterType<DoubleClickIgnoringItem>( uri, versionMajor, versionMinor, "DoubleClickIgnoringItem" );
        qmlRegisterTypesAndRevisions<TextureProviderObserver>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<TextureProviderIndirection>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<SGManipulator>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<AccessibleCompatAttached>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        const char* uri = "VLC.Widgets";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.Widgets
        qmlRegisterTypesAndRevisions<CSDThemeImage>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<ViewBlockingRectangle>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<RoundedCornerMask>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<FadingEdgeMask>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<PointingToolTipAttached>( uri, versionMajor );
#ifdef QT_QUICK_PRIVATE
        qmlRegisterTypesAndRevisions<ShaderEffectExt>(uri, versionMajor);
#endif

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    {
        // Type metadata is needed by the shared library UI even when the
        // optional backend is disabled. Registering types creates no models,
        // database or scanner; the UI only instantiates them with a live owner.
        const char* uri = "VLC.MediaLibrary";
        const int versionMajor = 1;
        const int versionMinor = 0;

        // @uri VLC.MediaLibrary
        // The optional backend may be disabled; the singleton then has no instance.
        if (MediaLib::getInstance())
            qmlRegisterTypesAndRevisions<MediaLib>(uri, versionMajor);

        qmlRegisterTypesAndRevisions<MLItemId>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLBaseModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLAlbumModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLArtistModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLAudioModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLGenreModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLUrlModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLMediaModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLVideoModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLRecentVideoModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLVideoGroupsModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLVideoFoldersModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLPlaylistListModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLPlaylistModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLBookmarkModel>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<MLRecentMediaModel>( uri, versionMajor );

        qmlRegisterTypesAndRevisions<PlaylistListContextMenu>( uri, versionMajor );
        qmlRegisterTypesAndRevisions<PlaylistMediaContextMenu>( uri, versionMajor );

        qmlRegisterModule(uri, versionMajor, versionMinor);
        qmlProtectModule(uri, versionMajor);
    }

    g_qmlTypesAreRegistered = true;
}

void MainUI::clearQMLTypes()
{
    qmlClearTypeRegistrations();
    g_qmlTypesAreRegistered = false;
    g_qmlTypesClearPending = false;
}

void MainUI::clearPendingQMLTypes()
{
    if (g_qmlTypesClearPending)
        clearQMLTypes();
}
