/* Copyright 2025 Maxim Iorsh <iorsh@users.sourceforge.net>
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:

 * Redistributions of source code must retain the above copyright notice, this
 * list of conditions and the following disclaimer.

 * Redistributions in binary form must reproduce the above copyright notice,
 * this list of conditions and the following disclaimer in the documentation
 * and/or other materials provided with the distribution.

 * The name of the author may not be used to endorse or promote products
 * derived from this software without specific prior written permission.

 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR ``AS IS'' AND ANY EXPRESS OR IMPLIED
 * WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
 * MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO
 * EVENT SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
 * SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
 * PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS;
 * OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
 * WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
 * OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF
 * ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 */
#pragma once

#include <iostream>
#include <map>
#include <memory>
#include <optional>
#include <cairomm/context.h>

#include "font_selector.hpp"
#include "layout_shim.hpp"
#include "i_printer.hpp"
#include "i_shaper.hpp"
#include "shaper_shim.hpp"

extern "C" {
#include "../fffreetype.h"
}

namespace ff::layout {

struct CairoFontRec {
    SplineFontProperties props;
    Cairo::RefPtr<Cairo::FtFontFace> face;
    std::shared_ptr<shapers::IShaper> shaper;
    SplineFont* sf;
    std::shared_ptr<FTC> freetype_context;

    ~CairoFontRec() { face.clear(); }
};

// A collection of all the available fonts. By convention, the first element is
// the default font (it doesn't need to be the regular face). The default font
// is used when no modifiers are specified.
using CairoFontList = std::vector<CairoFontRec>;

// size_t "font_idx" is an index into CairoPainter::cairo_list_.
using RichTextLineBuffer =
    std::vector<std::tuple<std::string, size_t /*font_idx*/, double /*size*/>>;
using RichTextLayout =
    std::vector<std::pair<RichTextLineBuffer, double /*height*/>>;
using PrintGlyphVec = std::vector<std::pair<int, SplineChar*>>;

class CairoContext : public ff::layout::PageContext {
 public:
    CairoContext(const Cairo::RefPtr<Cairo::Context>& cr) : cr_(cr) {}

    Cairo::RefPtr<Cairo::Context> cr_;
};

class CairoPrinterBase : public ff::layout::IPrinter {
 public:
    CairoPrinterBase(const Cairo::Rectangle& printable_area)
        : printable_area_(printable_area) {}

 protected:
    Cairo::Rectangle printable_area_;
};

class FullGlyphPrinter : public CairoPrinterBase {
 public:
    FullGlyphPrinter(std::shared_ptr<LayoutContext> context,
                     const Cairo::Rectangle& printable_area,
                     const PrintGlyphVec& print_map,
                     const CairoFontRec& font_rec,
                     const std::string& scaling_option);

    size_t page_count() const override;
    void draw_page(size_t page_number,
                   const ff::layout::PageContext* context) override;

    inline constexpr static std::string_view kScaleToPage = "scale_to_page";
    inline constexpr static std::string_view kScaleEmSize = "scale_to_em_size";
    inline constexpr static std::string_view kScaleMaxHeight =
        "scale_to_max_height";

 private:
    const double normalized_size_ = 1.0;

    std::shared_ptr<LayoutContext> context_;
    // TODO(iorsh): Storing reference is dangerous, consider other non-copying
    // storage options.
    const PrintGlyphVec& print_map_;
    const CairoFontRec& font_rec_;
    std::string scaling_option_;
    std::vector<Cairo::Glyph> cairo_glyphs_;
    mutable std::optional<std::pair<double, double>> sf_metrics_;

    // Get SplineFont ascent and descent in Cairo context units, normalized for
    // font size 1pt.
    std::pair<double, double> get_splinefont_metrics(
        const Cairo::RefPtr<Cairo::Context>& cr) const;

    std::tuple<double /*x_position*/, double /*y_position*/, double /*scale*/>
    calculate_full_glyph_location(
        const Cairo::RefPtr<Cairo::Context>& cr,
        const Cairo::Rectangle& shifted_printable_area,
        const Cairo::TextExtents& text_extents) const;
};

class FullDisplayPrinter : public CairoPrinterBase {
 public:
    FullDisplayPrinter(std::shared_ptr<LayoutContext> context,
                       const Cairo::Rectangle& printable_area,
                       const PrintGlyphVec& print_map,
                       const CairoFontRec& font_rec, double pointsize);

    size_t page_count() const override;
    void draw_page(size_t page_number,
                   const ff::layout::PageContext* context) override;

 private:
    const double left_code_area_width_ = 36;
    const double top_code_area_height_ = 12;
    double extravspace_;
    double extrahspace_;

    // A line of glyphs for full display. It has a prefix label, e.g. "05D0",
    // and a list of codepoints. All the index lists must have the same size,
    // which corresponds to the number of slots per line. An index can be -1,
    // which means no glyph should be drawn at that slot.
    struct GlyphLine {
        std::string label;
        bool encoded;
        // Unicode codepoints or TTF glyph indexes, according to the value of
        // the "encoded" flag
        std::vector<int> indexes;
    };

    std::shared_ptr<LayoutContext> context_;
    const PrintGlyphVec& print_map_;
    const CairoFontRec& font_rec_;
    double pointsize_;

    // Full glyph display (grid), split into lines
    std::vector<GlyphLine> glyph_lines_;
    size_t line_length_ = 16;

    // Pagination list for glyph_lines_, with i-th entry designating the
    // first line of the i-th page.
    std::vector<size_t> glyph_line_pagination_;

    // Returns vector of glyph lines.
    std::vector<GlyphLine> split_to_lines(size_t max_slots);
    void paginate(double char_area_height, double pointsize,
                  double extravspace);
    void draw_glyphs_line(const Cairo::RefPtr<Cairo::Context>& cr,
                          const GlyphLine& glyph_line, double y_start,
                          double left_code_area_width, double pointsize) const;
    void draw_labels(const Cairo::RefPtr<Cairo::Context>& cr, double y_start,
                     bool hex_labels) const;
};

class MultiSizePrinter : public CairoPrinterBase {
 public:
    MultiSizePrinter(const Cairo::RefPtr<Cairo::Context>& cr,
                     const Cairo::Rectangle& printable_area,
                     const PrintGlyphVec& print_map,
                     const CairoFontRec& font_rec,
                     const std::vector<double>& pointsizes);

    size_t page_count() const override;
    void draw_page(size_t page_number,
                   const ff::layout::PageContext* context) override;

 private:
    const PrintGlyphVec& print_map_;
    const CairoFontRec& font_rec_;
    std::vector<double> pointsizes_;

    double maximum_size_ = 1.0;
    double line_height_ = 1.3;
    int lines_per_page_ = 1;

    void draw_line_multisize(const Cairo::RefPtr<Cairo::Context>& cr,
                             int glyph_index, double y_start) const;
};

class SampleTextPrinter : public CairoPrinterBase {
 public:
    SampleTextPrinter(std::shared_ptr<LayoutContext> context,
                      const Cairo::RefPtr<Cairo::Context>& cr,
                      const Cairo::Rectangle& printable_area,
                      const CairoFontList& cairo_list,
                      const std::string& sample_text, Tag script, Tag lang,
                      const std::map<Tag, bool>& features);

    size_t page_count() const override { return pagination_list_.size(); }
    void draw_page(size_t page_number,
                   const ff::layout::PageContext* context) override;

 private:
    std::shared_ptr<LayoutContext> context_;
    // All the currently open faces.
    const CairoFontList& cairo_list_;

    std::string sample_text_;
    Tag script_;
    Tag lang_;
    std::map<Tag, bool> features_;

    // Vector of output lines with calculated height.
    RichTextLayout full_layout_;

    // Pagination list for full_layout_, with i-th entry designating the
    // first line of the i-th page.
    std::vector<size_t> pagination_list_;

    // Calculate height of single line
    double calculate_height(const Cairo::RefPtr<Cairo::Context>& cr,
                            const RichTextLineBuffer& line_buffer);

    // Calculate advance of a text string after shaping.
    double calculate_advance(const CairoFontRec& font_rec,
                             const std::string& text, double size);

    void calculate_layout(const Cairo::RefPtr<Cairo::Context>& cr,
                          const Cairo::Rectangle& printable_area,
                          const std::string& sample_text);
    void paginate(double layout_height);

    // Draw a single rich text buffer.
    void draw_line(const Cairo::RefPtr<Cairo::Context>& cr,
                   const RichTextLineBuffer& line_buffer, double width,
                   double y_baseline, Tag script, Tag lang,
                   const std::map<Tag, bool>& features);

    size_t get_font_index(const std::vector<ParsedTag>& parsed_tags) const;
    double get_size(const std::vector<ParsedTag>& parsed_tags) const;
};

class CairoPainter {
 public:
    CairoPainter(std::shared_ptr<LayoutContext> context);

    // The currently active face. By convention, the first element of the
    // CairoFontList is the default face, and it must always be present.
    const CairoFontRec& default_rec() const { return cairo_list_[0]; }

    std::vector<SplineFontProperties> get_font_list() const {
        std::vector<SplineFontProperties> font_list;
        for (const auto& font_rec : cairo_list_) {
            font_list.push_back(font_rec.props);
        }
        return font_list;
    }

    size_t page_count() const {
        return active_printer_ ? active_printer_->page_count() : 0;
    }
    void draw_page(size_t page_number, const layout::PageContext* context) {
        if (active_printer_) {
            active_printer_->draw_page(page_number, context);
        }
    }

    bool has_active_printer() const { return active_printer_ != nullptr; }
    void invalidate_active_printer() { active_printer_.reset(); }

    // Draw full font display as a character grid.
    void activate_full_display_printer(const Cairo::Rectangle& printable_area,
                                       double pointsize);

    // Draw glyphs scaled to fill the page.
    void activate_full_glyph_printer(const Cairo::Rectangle& printable_area,
                                     const std::string& scaling_option);

    // Draw each glyph in multiple sizes.
    void activate_multisize_printer(const Cairo::RefPtr<Cairo::Context>& cr,
                                    const Cairo::Rectangle& printable_area,
                                    const std::vector<double>& pointsizes);

    // Draw formatted sample text.
    void activate_sample_text_printer(const Cairo::RefPtr<Cairo::Context>& cr,
                                      const Cairo::Rectangle& printable_area,
                                      const std::string& sample_text,
                                      Tag script, Tag lang,
                                      const std::map<Tag, bool>& features);

 private:
    std::shared_ptr<LayoutContext> context_;

    // All the faces available to the painter.
    CairoFontList cairo_list_;

    // This map connects glyph indexes in the dumped TTF fonts to SplineChar
    // objects. Cairo needs TTF to render glyphs, so we need to know which
    // SplineChar corresponds to which TTF glyph index.
    //
    // Sorted with encoded glyph first (ordered by encoding), unencoded glyphs
    // second (ordered by glyph index).
    PrintGlyphVec print_map_;

    std::unique_ptr<ff::layout::IPrinter> active_printer_;

    CairoFontList create_cairo_list();

    void build_and_order_print_map();
};

std::pair<Cairo::RefPtr<Cairo::FtFontFace>, std::shared_ptr<FTC>>
create_cairo_face(SplineFont* sf);

void setup_context(const Cairo::RefPtr<Cairo::Context>& cr);
void init_document(const Cairo::RefPtr<Cairo::Context>& cr,
                   const Cairo::Rectangle& printable_area,
                   const std::string& document_title, double top_margin);

void draw_rule(const Cairo::RefPtr<Cairo::Context>& cr,
               const Cairo::Rectangle& box, double level, bool horizontal);
void draw_centered_text(const Cairo::RefPtr<Cairo::Context>& cr,
                        const Cairo::Rectangle& box, const std::string& text);
void draw_centered_glyph(const Cairo::RefPtr<Cairo::Context>& cr,
                         const Cairo::Rectangle& box,
                         unsigned long glyph_index);

}  // namespace ff::layout
