// SPDX-License-Identifier: GPL-2.0-or-later
#ifndef VLC_QT_MEDIA_FILE_SIZE_HPP
#define VLC_QT_MEDIA_FILE_SIZE_HPP

#include "qt.hpp"
#include "medialibrary/mlhelper.hpp"

#include <vlc_media_library.h>
#include <vlc_url.h>

#include <QCoreApplication>
#include <QFileInfo>
#include <QPointer>
#include <QThreadPool>

#include <functional>

/**
 * Looks up the size of a media's main file and reports it to the interface thread.
 *
 * The file itself is asked first and its answer counts, also for an empty file. When it cannot answer (not a local file, or
 * not reachable now), the size the media library recorded is used. Both can take
 * seconds on a network share, so they run on a pool thread. \p done is called
 * only for a known size, and never after \p context is gone; the caller checks
 * that the answer is still about the media it shows.
 */
inline void requestMediaFileSize( qt_intf_t *intf, const QByteArray &mrl, QObject *context,
                                  std::function<void( qint64 )> done )
{
    if( mrl.isEmpty() )
        return;
    vlc_medialibrary_t *const ml = vlc_ml_instance_get( intf );
    QThreadPool::globalInstance()->start(
        [ml, mrl, self = QPointer<QObject>( context ), done = std::move( done )]()
    {
        qint64 size = -1; // unknown
        if( char *path = vlc_uri2path( mrl.constData() ) )
        {
            const QFileInfo file( qfu( path ) );
            free( path );
            if( file.isFile() )
                size = file.size();
        }
        if( size < 0 && ml )
        {
            const ml_unique_ptr<vlc_ml_media_t> media { vlc_ml_get_media_by_mrl( ml, mrl.constData() ) };
            if( media && media->p_files )
            {
                for( const vlc_ml_file_t &file: ml_range_iterate<vlc_ml_file_t>( media->p_files ) )
                {
                    if( file.i_type == VLC_ML_FILE_TYPE_MAIN )
                    {
                        if( file.i_size > 0 ) // 0: never recorded
                            size = file.i_size;
                        break;
                    }
                }
            }
        }
        if( size < 0 )
            return; // unknown, e.g. streams
        QMetaObject::invokeMethod( qApp, [self, size, done]()
        {
            if( self )
                done( size );
        }, Qt::QueuedConnection );
    } );
}

#endif
