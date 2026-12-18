/**
 * RealtimeTreeSync — Shared multi-device real-time sync powered by Supabase Postgres,
 * Supabase Realtime (postgres_changes), and Supabase Storage (ornament-media).
 *
 * Uses the modern publishable API key (safe for public browsers; protected by Postgres RLS
 * and server-side bcrypt Admin PIN verification for bulk tree clear).
 */
import { createClient } from 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.49.4/+esm';

export const SUPABASE_URL = 'https://fbwvlapohheoupgsvqnf.supabase.co';
export const SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_J3bfu5lhzuiWOQcbH4ArWQ_0l9iXmWm';
const STORAGE_BUCKET = 'ornament-media';
const CLIENT_ID_KEY = 'christmas-client-id';

function getOrCreateClientId() {
  try {
    let id = localStorage.getItem(CLIENT_ID_KEY);
    if (!id) {
      id = (crypto.randomUUID?.() || `dev-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`);
      localStorage.setItem(CLIENT_ID_KEY, id);
    }
    return id;
  } catch {
    return `dev-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  }
}

export function resolveRoomId() {
  const raw = new URLSearchParams(location.search).get('room') || 'deploy-your-dream';
  const clean = raw.toLowerCase().replace(/[^a-z0-9-_]/g, '').slice(0, 48);
  return clean || 'deploy-your-dream';
}

function dataUrlToBlob(dataUrl) {
  const [header, b64] = dataUrl.split(',');
  const mime = (header.match(/data:([^;]+)/) || [])[1] || 'image/webp';
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const ext = mime.includes('webp') ? 'webp' : mime.includes('png') ? 'png' : 'jpg';
  return { blob: new Blob([bytes], { type: mime }), mime, ext };
}

export function rowToDecor(row) {
  return {
    id: row.id,
    kind: row.kind,
    name: row.name || '',
    wish: row.wish || '',
    customText: Boolean(row.custom_text),
    photo: row.photo_url || '',
    artworkData: row.artwork_url || '',
    artworkStyle: row.artwork_style || '',
    h: Number(row.h ?? 0.46),
    a: Number(row.a ?? 0),
    size: Number(row.size ?? 1.05),
    rotY: Number(row.rot_y ?? 0),
    clientId: row.client_id || '',
  };
}

export class RealtimeTreeSync {
  constructor(roomId = resolveRoomId()) {
    this.roomId = roomId;
    this.clientId = getOrCreateClientId();
    this.supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
      auth: { persistSession: false, autoRefreshToken: false },
      realtime: { params: { eventsPerSecond: 10 } },
    });
    this.channel = null;
    this.connected = false;
    this.uploadCache = new Map();
  }

  async ensureCloudMediaUrl(src, folder = 'media') {
    if (!src) return '';
    if (/^https?:\/\//i.test(src)) return src;
    if (!src.startsWith('data:')) return src;
    if (this.uploadCache.has(src)) return this.uploadCache.get(src);

    const { blob, mime, ext } = dataUrlToBlob(src);
    const uid = crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
    const path = `${this.roomId}/${folder}/${uid}.${ext}`;

    const { error } = await this.supabase.storage
      .from(STORAGE_BUCKET)
      .upload(path, blob, { contentType: mime, cacheControl: '31536000', upsert: false });

    if (error) {
      throw error;
    }

    const { data } = this.supabase.storage.from(STORAGE_BUCKET).getPublicUrl(path);
    const publicUrl = data?.publicUrl || '';
    if (publicUrl) this.uploadCache.set(src, publicUrl);
    return publicUrl;
  }

  async fetchAll() {
    const { data, error } = await this.supabase
      .from('tree_ornaments')
      .select('*')
      .eq('room_id', this.roomId)
      .order('created_at', { ascending: true });

    if (error) throw error;
    return (data || []).map(rowToDecor);
  }

  async insertOrnament(decor) {
    const photoUrl = decor.photo ? await this.ensureCloudMediaUrl(decor.photo, 'photos') : '';
    const artworkUrl = decor.artworkData ? await this.ensureCloudMediaUrl(decor.artworkData, 'artwork') : '';

    const { data, error } = await this.supabase
      .from('tree_ornaments')
      .insert({
        room_id: this.roomId,
        kind: decor.kind,
        name: (decor.name || '').slice(0, 60),
        wish: (decor.wish || '').slice(0, 280),
        custom_text: Boolean(decor.customText),
        photo_url: photoUrl,
        artwork_url: artworkUrl,
        artwork_style: (decor.artworkStyle || '').slice(0, 24),
        h: Number(decor.h),
        a: Number(decor.a),
        size: Number(decor.size),
        rot_y: Number(decor.rotY || 0),
        client_id: this.clientId,
      })
      .select('*')
      .single();

    if (error) throw error;
    return rowToDecor(data);
  }

  async updateOrnament(id, decor) {
    if (!id) return null;
    const photoUrl = decor.photo ? await this.ensureCloudMediaUrl(decor.photo, 'photos') : '';
    const artworkUrl = decor.artworkData ? await this.ensureCloudMediaUrl(decor.artworkData, 'artwork') : '';

    const { data, error } = await this.supabase
      .from('tree_ornaments')
      .update({
        kind: decor.kind,
        name: (decor.name || '').slice(0, 60),
        wish: (decor.wish || '').slice(0, 280),
        custom_text: Boolean(decor.customText),
        photo_url: photoUrl,
        artwork_url: artworkUrl,
        artwork_style: (decor.artworkStyle || '').slice(0, 24),
        h: Number(decor.h),
        a: Number(decor.a),
        size: Number(decor.size),
        rot_y: Number(decor.rotY || 0),
      })
      .eq('id', id)
      .eq('room_id', this.roomId)
      .select('*')
      .single();

    if (error) throw error;
    return rowToDecor(data);
  }

  async deleteOrnament(id) {
    if (!id) return;
    const { error } = await this.supabase
      .from('tree_ornaments')
      .delete()
      .eq('id', id)
      .eq('room_id', this.roomId);

    if (error) throw error;
  }

  async clearRoomWithPin(pin) {
    const { data, error } = await this.supabase.rpc('clear_room_ornaments', {
      p_room_id: this.roomId,
      p_pin: String(pin || '').trim(),
    });
    if (error) throw error;
    return Number(data || 0);
  }

  subscribe({ onInsert, onUpdate, onDelete, onStatus } = {}) {
    if (this.channel) {
      this.supabase.removeChannel(this.channel);
    }
    this.channel = this.supabase
      .channel(`tree-room:${this.roomId}`)
      .on(
        'postgres_changes',
        {
          event: '*',
          schema: 'public',
          table: 'tree_ornaments',
          filter: `room_id=eq.${this.roomId}`,
        },
        (payload) => {
          if (payload.eventType === 'INSERT' && payload.new) {
            onInsert?.(rowToDecor(payload.new));
          } else if (payload.eventType === 'UPDATE' && payload.new) {
            onUpdate?.(rowToDecor(payload.new));
          } else if (payload.eventType === 'DELETE' && payload.old?.id) {
            onDelete?.(payload.old.id);
          }
        }
      )
      .subscribe((status) => {
        this.connected = status === 'SUBSCRIBED';
        onStatus?.(status);
      });
  }
}
