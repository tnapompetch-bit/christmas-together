/**
 * OrnamentCatalog — Manifest-driven catalog organizing ornaments into 4 categories:
 *   1. classic          (Classic Christmas — 3D GLB collectibles)
 *   2. nompong-3d       (NomPong 3D Collection — sculpted 3D GLB characters)
 *   3. nompong-artwork  (NomPong Original Artwork — intentionally 2D/acrylic/framed image products + QR)
 *   4. photo            (Personalized Photo Ornaments — user-uploaded photos)
 *
 * Maintains 100% backward compatibility with legacy V3 keys (ball, bell, gift, snow, candy, star, nompong, elf, card, wreath).
 */

export const CATEGORIES = [
  { id: 'classic', label: 'Classic Christmas', short: 'Classic' },
  { id: 'nompong-3d', label: 'NomPong 3D', short: 'NomPong 3D' },
  { id: 'nompong-artwork', label: 'Custom Artwork', short: 'Artwork' },
  { id: 'photo', label: 'Photo Ornaments', short: 'Photos' },
];

export const LEGACY_KEY_MAP = {
  ball: 'classic-bauble',
  bell: 'classic-bell',
  gift: 'classic-gift',
  snow: 'classic-snowflake',
  candy: 'classic-candy-cane',
  star: 'classic-star',
  nompong: 'nompong-reindeer',
  elf: 'photo-circle',
};

export const PHOTO_ITEMS = [
  {
    id: 'card',
    displayName: 'Framed Portrait',
    category: 'photo',
    type: 'photo',
    needsPhoto: true,
    member: true,
    icon: '🖼️',
    description: 'Brushed gold portrait frame with photo, name, and holiday wish.',
    recommendedScale: 1.15,
  },
  {
    id: 'photo-circle',
    displayName: 'Circular Medallion',
    category: 'photo',
    type: 'photo',
    needsPhoto: true,
    member: true,
    icon: '⭕',
    description: 'Beveled brass circular photo medallion with glass sheen.',
    recommendedScale: 1.12,
  },
  {
    id: 'photo-bauble',
    displayName: 'Photo Bauble',
    category: 'photo',
    type: 'photo',
    needsPhoto: true,
    member: true,
    icon: '🔮',
    description: 'Cranberry glass bauble with custom framed photo inset.',
    recommendedScale: 1.10,
  },
];

// Built-in local-only artwork presets were removed so public builds have zero broken thumbnails.
// Users can upload their own custom PNG/WebP/JPG artwork directly in the Artwork tab.
export const ARTWORK_ITEMS = [];

const CUSTOM_ART_STORAGE_KEY = 'christmas-custom-artworks-v1';

export class OrnamentCatalog {
  constructor() {
    this.manifest = null;
    this.glbAssets = [];
    this.customArtworks = [];
    this.items = [];
    this.byId = new Map();
    this.byLegacy = new Map();
  }

  _loadCustomArtworks() {
    try {
      const raw = JSON.parse(localStorage.getItem(CUSTOM_ART_STORAGE_KEY));
      if (Array.isArray(raw)) {
        return raw.filter((x) => x && x.id && x.artworkPath);
      }
    } catch {}
    return [];
  }

  _saveCustomArtworks() {
    try {
      localStorage.setItem(CUSTOM_ART_STORAGE_KEY, JSON.stringify(this.customArtworks));
      return true;
    } catch {
      return false;
    }
  }

  _rebuildIndex() {
    this.items = [...this.glbAssets, ...ARTWORK_ITEMS, ...this.customArtworks, ...PHOTO_ITEMS];
    this.byId.clear();
    this.byLegacy.clear();
    for (const item of this.items) {
      this.byId.set(item.id, item);
      if (item.legacyKey) {
        this.byLegacy.set(item.legacyKey, item);
      }
    }
  }

  async load(manifestUrl = './assets/manifest.json') {
    let glbAssets = [];
    try {
      const res = await fetch(manifestUrl, { cache: 'no-store' });
      if (res.ok) {
        this.manifest = await res.json();
        glbAssets = (this.manifest.assets || []).map((a) => ({
          ...a,
          type: 'glb',
          needsPhoto: false,
          member: false,
        }));
      }
    } catch (err) {
      console.warn('[OrnamentCatalog] Failed to load manifest.json, using fallback catalog:', err);
    }

    this.glbAssets = glbAssets;
    this.customArtworks = this._loadCustomArtworks();
    this._rebuildIndex();
    return this.items;
  }

  addCustomArtwork({ displayName, style = 'acrylic', dataUrl }) {
    const item = {
      id: `art-custom-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      displayName: (displayName || 'Custom Artwork').slice(0, 32),
      category: 'nompong-artwork',
      type: 'artwork',
      style,
      artworkPath: dataUrl,
      thumbnailPath: dataUrl,
      needsPhoto: false,
      member: false,
      isCustom: true,
      recommendedScale: 1.12,
      description: 'Custom uploaded artwork ornament.',
    };
    this.customArtworks.push(item);
    const saved = this._saveCustomArtworks();
    if (!saved) {
      this.customArtworks.pop();
      return null;
    }
    this._rebuildIndex();
    return item;
  }

  updateCustomArtworkStyle(id, style) {
    const found = this.customArtworks.find((x) => x.id === id);
    if (!found) return null;
    found.style = style;
    this._saveCustomArtworks();
    this._rebuildIndex();
    return found;
  }

  removeCustomArtwork(id) {
    const before = this.customArtworks.length;
    this.customArtworks = this.customArtworks.filter((x) => x.id !== id);
    if (this.customArtworks.length !== before) {
      this._saveCustomArtworks();
      this._rebuildIndex();
      return true;
    }
    return false;
  }

  resolve(kindOrId, useDraftGLB = true) {
    if (this.byId.has(kindOrId)) {
      return this.byId.get(kindOrId);
    }
    if (useDraftGLB && this.byLegacy.has(kindOrId)) {
      return this.byLegacy.get(kindOrId);
    }
    if (useDraftGLB && LEGACY_KEY_MAP[kindOrId] && this.byId.has(LEGACY_KEY_MAP[kindOrId])) {
      return this.byId.get(LEGACY_KEY_MAP[kindOrId]);
    }
    return this.items[0] || PHOTO_ITEMS[0];
  }

  getByCategory(catId) {
    return this.items.filter((i) => i.category === catId);
  }

  isKnownKind(kind) {
    return this.byId.has(kind) || kind in LEGACY_KEY_MAP || kind === 'wreath' || String(kind).startsWith('art-custom-');
  }
}
