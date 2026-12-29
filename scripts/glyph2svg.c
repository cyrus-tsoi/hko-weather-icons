/*
 * glyph2svg.c — Extract exact vector SVG path outlines from TrueType/OpenType
 * (including TTC collections like NotoSansCJK-Bold.ttc) using libfreetype.
 *
 * Usage:
 *   glyph2svg <font_path> <family_name> <utf8_text>
 *
 * Outputs JSON to stdout:
 *   {
 *     "family": "...",
 *     "units_per_em": 1000,
 *     "ascender": 880,
 *     "descender": -120,
 *     "glyphs": [
 *       {"cp": 20094, "advance": 1000, "bbox": [xMin, yMin, xMax, yMax], "d": "M...Z"},
 *       ...
 *     ]
 *   }
 *
 * Note: FreeType Y points UP; output coordinates flip Y (y -> -y) so they are
 * ready for SVG (Y points DOWN).
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_OUTLINE_H
#include FT_BBOX_H

typedef struct {
    char *buf;
    size_t len;
    size_t cap;
    int need_space;
} PathBuf;

static void pb_init(PathBuf *p) {
    p->cap = 1024;
    p->len = 0;
    p->buf = malloc(p->cap);
    p->buf[0] = '\0';
    p->need_space = 0;
}

static void pb_free(PathBuf *p) {
    free(p->buf);
    p->buf = NULL;
    p->len = p->cap = 0;
}

static void pb_append(PathBuf *p, const char *s) {
    size_t slen = strlen(s);
    if (p->len + slen + 16 >= p->cap) {
        p->cap = (p->cap + slen + 1024) * 2;
        p->buf = realloc(p->buf, p->cap);
    }
    memcpy(p->buf + p->len, s, slen);
    p->len += slen;
    p->buf[p->len] = '\0';
}

static int move_to_fn(const FT_Vector *to, void *user) {
    PathBuf *p = (PathBuf *)user;
    char tmp[128];
    if (p->len > 0) pb_append(p, "Z ");
    snprintf(tmp, sizeof(tmp), "M%ld %ld", to->x, -to->y);
    pb_append(p, tmp);
    return 0;
}

static int line_to_fn(const FT_Vector *to, void *user) {
    PathBuf *p = (PathBuf *)user;
    char tmp[128];
    snprintf(tmp, sizeof(tmp), "L%ld %ld", to->x, -to->y);
    pb_append(p, tmp);
    return 0;
}

static int conic_to_fn(const FT_Vector *ctrl, const FT_Vector *to, void *user) {
    PathBuf *p = (PathBuf *)user;
    char tmp[256];
    snprintf(tmp, sizeof(tmp), "Q%ld %ld %ld %ld",
             ctrl->x, -ctrl->y, to->x, -to->y);
    pb_append(p, tmp);
    return 0;
}

static int cubic_to_fn(const FT_Vector *c1, const FT_Vector *c2,
                       const FT_Vector *to, void *user) {
    PathBuf *p = (PathBuf *)user;
    char tmp[384];
    snprintf(tmp, sizeof(tmp), "C%ld %ld %ld %ld %ld %ld",
             c1->x, -c1->y, c2->x, -c2->y, to->x, -to->y);
    pb_append(p, tmp);
    return 0;
}

static unsigned long next_utf8(const unsigned char **s) {
    const unsigned char *p = *s;
    if (*p == 0) return 0;
    unsigned long cp;
    if (*p < 0x80) {
        cp = *p++;
    } else if ((*p & 0xE0) == 0xC0) {
        cp = ((*p++ & 0x1F) << 6);
        cp |= (*p++ & 0x3F);
    } else if ((*p & 0xF0) == 0xE0) {
        cp = ((*p++ & 0x0F) << 12);
        cp |= ((*p++ & 0x3F) << 6);
        cp |= (*p++ & 0x3F);
    } else {
        cp = ((*p++ & 0x07) << 18);
        cp |= ((*p++ & 0x3F) << 12);
        cp |= ((*p++ & 0x3F) << 6);
        cp |= (*p++ & 0x3F);
    }
    *s = p;
    return cp;
}

static void print_json_escaped(const char *s) {
    putchar('"');
    for (; *s; s++) {
        if (*s == '"' || *s == '\\') putchar('\\');
        putchar(*s);
    }
    putchar('"');
}

int main(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "Usage: %s <font_path> <family_name> <utf8_text>\n", argv[0]);
        return 1;
    }
    const char *font_path = argv[1];
    const char *target_family = argv[2];
    const unsigned char *text = (const unsigned char *)argv[3];

    FT_Library lib;
    if (FT_Init_FreeType(&lib)) {
        fprintf(stderr, "FT_Init_FreeType failed\n");
        return 1;
    }

    FT_Face probe;
    if (FT_New_Face(lib, font_path, 0, &probe)) {
        fprintf(stderr, "FT_New_Face failed for %s\n", font_path);
        return 1;
    }
    FT_Long num_faces = probe->num_faces;
    FT_Done_Face(probe);

    FT_Face face = NULL;
    for (FT_Long i = 0; i < num_faces; i++) {
        FT_Face cand;
        if (FT_New_Face(lib, font_path, i, &cand)) continue;
        if (cand->family_name && strcmp(cand->family_name, target_family) == 0) {
            face = cand;
            break;
        }
        FT_Done_Face(cand);
    }
    if (!face) {
        fprintf(stderr, "Family '%s' not found in %s (%ld faces)\n",
                target_family, font_path, num_faces);
        return 2;
    }

    FT_Outline_Funcs funcs = {0};
    funcs.move_to = move_to_fn;
    funcs.line_to = line_to_fn;
    funcs.conic_to = conic_to_fn;
    funcs.cubic_to = cubic_to_fn;

    printf("{\"family\":");
    print_json_escaped(face->family_name);
    printf(",\"units_per_em\":%u,\"ascender\":%d,\"descender\":%d,\"glyphs\":[",
           face->units_per_EM, face->ascender, face->descender);

    int first = 1;
    unsigned long cp;
    while ((cp = next_utf8(&text)) != 0) {
        if (!first) putchar(',');
        first = 0;

        FT_UInt gidx = FT_Get_Char_Index(face, cp);
        if (gidx == 0 && cp != ' ') {
            fprintf(stderr, "Missing glyph for U+%04lX in %s\n", cp, target_family);
            return 3;
        }
        if (FT_Load_Glyph(face, gidx, FT_LOAD_NO_SCALE)) {
            fprintf(stderr, "FT_Load_Glyph failed for U+%04lX\n", cp);
            return 4;
        }
        FT_BBox bbox = {0, 0, 0, 0};
        PathBuf pb;
        pb_init(&pb);
        if (face->glyph->outline.n_contours > 0) {
            FT_Outline_Get_BBox(&face->glyph->outline, &bbox);
            FT_Outline_Decompose(&face->glyph->outline, &funcs, &pb);
            if (pb.len > 0) pb_append(&pb, "Z");
        }
        /* Output bbox in SVG Y-down coordinates: [xMin, -yMax, xMax, -yMin] */
        printf("{\"cp\":%lu,\"advance\":%ld,\"bbox\":[%ld,%ld,%ld,%ld],\"d\":",
               cp, face->glyph->advance.x,
               bbox.xMin, -bbox.yMax, bbox.xMax, -bbox.yMin);
        print_json_escaped(pb.buf);
        putchar('}');
        pb_free(&pb);
    }
    printf("]}\n");

    FT_Done_Face(face);
    FT_Done_FreeType(lib);
    return 0;
}
