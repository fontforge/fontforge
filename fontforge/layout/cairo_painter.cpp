/* Copyright 2024 Maxim Iorsh <iorsh@users.sourceforge.net>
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

#include "cairo_painter.hpp"

#include <algorithm>
#include <array>
#include <charconv>
#include <regex>
#include <sstream>
#include <set>

#include "gutils.h"
#include "ustring.h"

namespace ff::layout {

// All dimensions are in points
const double margin_ = 36;
const double top_margin_ = 96;
const double page_title_height_ = 12;
const double full_glyph_top_margin_ = margin_ + page_title_height_;

static std::pair<Cairo::RefPtr<Cairo::FtFontFace>, std::shared_ptr<FTC>>
create_cairo_face(SplineFont* sf);

static void setup_context(const Cairo::RefPtr<Cairo::Context>& cr);
static void init_document(const Cairo::RefPtr<Cairo::Context>& cr,
                          const Cairo::Rectangle& printable_area,
                          const std::string& document_title, double top_margin);

static void draw_rule(const Cairo::RefPtr<Cairo::Context>& cr,
                      const Cairo::Rectangle& box, double level,
                      bool horizontal);
static void draw_centered_text(const Cairo::RefPtr<Cairo::Context>& cr,
                               const Cairo::Rectangle& box,
                               const std::string& text);
static void draw_centered_glyph(const Cairo::RefPtr<Cairo::Context>& cr,
                                const Cairo::Rectangle& box,
                                unsigned long glyph_index);

//////////////////////////////////////////////////////////////////////////////
//                             FullGlyphPrinter                             //
//////////////////////////////////////////////////////////////////////////////

FullGlyphPrinter::FullGlyphPrinter(std::shared_ptr<LayoutContext> context,
                                   const Cairo::Rectangle& printable_area,
                                   const PrintGlyphVec& print_map,
                                   const CairoFontRec& font_rec,
                                   const std::string& scaling_option)
    : CairoPrinterBase(printable_area),
      context_(context),
      print_map_(print_map),
      font_rec_(font_rec),
      scaling_option_(scaling_option) {
    if (scaling_option_ == kScaleMaxHeight) {
        // Collect all glyphs to determine maximum y-extents
        cairo_glyphs_.resize(print_map_.size());
        std::transform(
            print_map_.begin(), print_map_.end(), cairo_glyphs_.begin(),
            [](const PrintGlyphVec::value_type& p) {
                return Cairo::Glyph{(unsigned long)p.first, 0.0, 0.0};
            });
    }
}

size_t FullGlyphPrinter::page_count() const { return print_map_.size(); }

void FullGlyphPrinter::draw_page(size_t page_number,
                                 const PageContext* context) {
    auto* cairo_ctx = dynamic_cast<const CairoContext*>(context);
    if (!cairo_ctx) {
        std::cerr << "Invalid page context passed to FullGlyphPrinter"
                  << std::endl;
        return;
    }

    // Locate the desired glyph
    if (page_number >= print_map_.size()) {
        return;
    }
    auto cr = cairo_ctx->cr_;
    auto glyph_it = print_map_.begin() + page_number;

    // Print page title for glyph
    std::string page_title(context_->get_name(glyph_it->second));
    page_title += " from ";
    page_title += font_rec_.props.full_name;
    init_document(cr, printable_area_, page_title, full_glyph_top_margin_);

    // We are already in point units. Further rescale surface, exclude the top
    // margin and the glyph title
    cr->translate(0, full_glyph_top_margin_);
    Cairo::Rectangle shifted_printable_area{
        0, 0, printable_area_.width,
        printable_area_.height - full_glyph_top_margin_};

    // Retrieve the font metrics in normalized size
    auto [sf_ascent, sf_descent] = get_splinefont_metrics(cr);

    // Glyph metrics in normalized size
    cr->set_font_face(font_rec_.face);
    cr->set_font_size(normalized_size_);

    Cairo::Glyph glyph{(unsigned long)glyph_it->first, 0.0, 0.0};
    Cairo::TextExtents text_extents;
    cr->get_glyph_extents({glyph}, text_extents);

    auto [x_min, y_min, glyph_scale] =
        calculate_full_glyph_location(cr, shifted_printable_area, text_extents);

    cr->scale(glyph_scale, glyph_scale);
    cr->translate(-x_min, shifted_printable_area.height / glyph_scale + y_min);
    Cairo::Rectangle na{shifted_printable_area.x / glyph_scale + x_min,
                        shifted_printable_area.y / glyph_scale -
                            shifted_printable_area.height / glyph_scale - y_min,
                        shifted_printable_area.width / glyph_scale,
                        shifted_printable_area.height / glyph_scale};

    cr->show_glyphs({glyph});

    cr->set_line_width(0.002);

    // TODO(iorsh): extend lines by tiny dashes
    draw_rule(cr, na, 0, false);
    draw_rule(cr, na, text_extents.x_advance, false);
    draw_rule(cr, na, 0, true);
    draw_rule(cr, na, -sf_ascent, true);
    draw_rule(cr, na, -sf_descent, true);
}

std::pair<double, double> FullGlyphPrinter::get_splinefont_metrics(
    const Cairo::RefPtr<Cairo::Context>& cr) const {
    // If metrics are already calculated, return them.
    if (sf_metrics_) {
        return *sf_metrics_;
    }

    // Make sure the context state is not changed by accident.
    cr->save();

    // Retrieve the font and glyph metrics in normalized size 1 pt.
    cr->set_font_face(font_rec_.face);
    cr->set_font_size(normalized_size_);

    // Retrieve the real ascender and descender in Cairo context units
    const SplineFontProperties& sf_properties = font_rec_.props;
    Cairo::FontExtents font_extents;
    cr->get_font_extents(font_extents);

    Cairo::Matrix I = Cairo::identity_matrix();
    Cairo::RefPtr<Cairo::FtScaledFont> ft_scaled =
        Cairo::FtScaledFont::create(font_rec_.face, I, I);

    // Retrieve the real ascender and descender in font units (like in
    // SplineFont)
    FT_Face face = ft_scaled->lock_face();
    FT_Short ft_ascender = face->ascender;
    FT_Short ft_descender = face->descender;
    ft_scaled->unlock_face();

    // Fontforge SplineFont::ascent doesn't always become the real ascent value
    // in the font. OS/2 metrics can modify that. Convert the FontForge ascent
    // value from font units to Cairo units:
    double scale = (ft_ascender - ft_descender) != 0
                       ? (double)(font_extents.ascent + font_extents.descent) /
                             (ft_ascender - ft_descender)
                       : 1000;
    sf_metrics_ = {sf_properties.ascent * scale,
                   -sf_properties.descent * scale};

    cr->restore();

    return *sf_metrics_;
}

std::tuple<double /*x_position*/, double /*y_position*/, double /*scale*/>
FullGlyphPrinter::calculate_full_glyph_location(
    const Cairo::RefPtr<Cairo::Context>& cr,
    const Cairo::Rectangle& printable_area,
    const Cairo::TextExtents& text_extents) const {
    auto [sf_ascent, sf_descent] = get_splinefont_metrics(cr);
    double x_min = 0, y_min = 0, scale = 1;
    double pointsize = 0;
    if (scaling_option_ == kScaleToPage) {
        x_min = std::min(0.0, text_extents.x_bearing);
        double x_max = std::max(text_extents.x_advance,
                                text_extents.width + text_extents.x_bearing);
        y_min =
            std::min(sf_descent, -text_extents.y_bearing - text_extents.height);
        double y_max = std::max(sf_ascent, -text_extents.y_bearing);

        double x_scale =
            (x_max > x_min) ? printable_area.width / (x_max - x_min) : 1000;
        double y_scale =
            (y_max > y_min) ? printable_area.height / (y_max - y_min) : 1000;
        scale = std::min(x_scale, y_scale);
    } else if (scaling_option_ == kScaleEmSize) {
        x_min = std::min(0.0, text_extents.x_bearing);
        y_min = sf_descent;
        double y_max = sf_ascent;

        double y_scale = printable_area.height / (y_max - y_min);
        scale = y_scale;
    } else if (scaling_option_ == kScaleMaxHeight) {
        Cairo::TextExtents big_text_extents;
        cr->get_glyph_extents(cairo_glyphs_, big_text_extents);
        x_min = std::min(0.0, text_extents.x_bearing);
        y_min = -big_text_extents.y_bearing - big_text_extents.height;
        double y_max = -big_text_extents.y_bearing;

        double y_scale = printable_area.height / (y_max - y_min);
        scale = y_scale;
    }

    return {x_min, y_min, scale};
}

//////////////////////////////////////////////////////////////////////////////
//                             MultiSizePrinter                             //
//////////////////////////////////////////////////////////////////////////////

MultiSizePrinter::MultiSizePrinter(const Cairo::RefPtr<Cairo::Context>& cr,
                                   const Cairo::Rectangle& printable_area,
                                   const PrintGlyphVec& print_map,
                                   const CairoFontRec& font_rec,
                                   const std::vector<double>& pointsizes)
    : CairoPrinterBase(printable_area),
      print_map_(print_map),
      font_rec_(font_rec),
      pointsizes_(pointsizes) {
    if (pointsizes_.empty()) {
        return;
    }

    maximum_size_ = *std::max_element(pointsizes_.begin(), pointsizes_.end());
    // Compute line height by maximum glyph size
    Cairo::FontExtents font_extents;
    cr->set_font_size(maximum_size_);
    cr->get_font_extents(font_extents);
    line_height_ = font_extents.height;

    double char_area_height = printable_area.height - margin_ - top_margin_;
    lines_per_page_ =
        static_cast<int>(std::floor(char_area_height / line_height_));
    lines_per_page_ = std::max(lines_per_page_, 1);
}

void MultiSizePrinter::draw_page(size_t page_nr, const PageContext* context) {
    auto* cairo_ctx = dynamic_cast<const CairoContext*>(context);
    if (!cairo_ctx) {
        std::cerr << "Invalid page context passed to MultiSizePrinter"
                  << std::endl;
        return;
    }

    auto cr = cairo_ctx->cr_;

    init_document(cr, printable_area_,
                  std::string("Sample Sizes of ") + font_rec_.props.full_name,
                  top_margin_);

    // Set the user font face
    cr->set_font_face(font_rec_.face);

    double y_start = top_margin_;
    for (size_t i = page_nr * lines_per_page_;
         i <
         std::min((page_nr + 1) * lines_per_page_, (size_t)print_map_.size());
         ++i) {
        draw_line_multisize(cr, print_map_[i].first, y_start);
        y_start += line_height_;
    }
}

void MultiSizePrinter::draw_line_multisize(
    const Cairo::RefPtr<Cairo::Context>& cr, int glyph_index,
    double y_start) const {
    Cairo::Glyph glyph{(unsigned long)glyph_index, 0, y_start + line_height_};

    for (double size : pointsizes_) {
        Cairo::TextExtents text_extents;
        cr->set_font_size(size);
        cr->get_glyph_extents({glyph}, text_extents);
        cr->show_glyphs({glyph});

        glyph.x += text_extents.x_advance;
    }
}

size_t MultiSizePrinter::page_count() const {
    if (print_map_.empty()) {
        return 1;
    } else {
        return (print_map_.size() - 1) / lines_per_page_ + 1;
    }
}

//////////////////////////////////////////////////////////////////////////////
//                            FullDisplayPrinter                            //
//////////////////////////////////////////////////////////////////////////////

FullDisplayPrinter::FullDisplayPrinter(std::shared_ptr<LayoutContext> context,
                                       const Cairo::Rectangle& printable_area,
                                       const PrintGlyphVec& print_map,
                                       const CairoFontRec& font_rec,
                                       double pointsize)
    : CairoPrinterBase(printable_area),
      context_(context),
      print_map_(print_map),
      font_rec_(font_rec),
      pointsize_(pointsize) {
    extravspace_ = pointsize_ / 6;
    extrahspace_ = pointsize_ / 3;

    double char_area_width =
        printable_area.width - margin_ * 2 - left_code_area_width_;
    double char_area_height =
        printable_area.height - margin_ - top_margin_ - top_code_area_height_;
    int max_slots = static_cast<int>(
        std::floor(char_area_width / (extrahspace_ + pointsize_)));

    glyph_lines_ = split_to_lines(max_slots);
    paginate(char_area_height, pointsize_, extravspace_);
}

size_t FullDisplayPrinter::page_count() const {
    return glyph_line_pagination_.empty() ? 1 : glyph_line_pagination_.size();
}

std::vector<FullDisplayPrinter::GlyphLine> FullDisplayPrinter::split_to_lines(
    size_t max_slots) {
    std::vector<GlyphLine> glyph_lines;
    if (print_map_.empty()) {
        return glyph_lines;
    }

    int unicodeenc;
    context_->get_encoding(print_map_.front().second, &unicodeenc, NULL);
    bool no_encoded_glyphs = unicodeenc == -1;

    if (no_encoded_glyphs) {
        line_length_ = (max_slots >= 20)   ? 20
                       : (max_slots >= 10) ? 10
                       : (max_slots >= 5)  ? 5
                       : (max_slots >= 2)  ? 2
                                           : 1;
    } else {
        // We want 2^n slots in a line, for the simplicity of hexadecimal
        // representation.
        line_length_ = (max_slots >= 16)  ? 16
                       : (max_slots >= 8) ? 8
                       : (max_slots >= 4) ? 4
                       : (max_slots >= 2) ? 2
                                          : 1;
    }

    // Group encoded glyphs into lines.
    std::map<int, std::vector<std::pair<int /*index*/, int /*codepoint*/>>>
        cp_lines;
    PrintGlyphVec::const_iterator map_it = print_map_.begin();
    for (; map_it != print_map_.end(); ++map_it) {
        int codepoint;
        context_->get_encoding(map_it->second, &codepoint, NULL);
        if (codepoint == -1) {
            break;
        }

        // round to a multiple of line_length
        int prefix = codepoint / line_length_ * line_length_;

        cp_lines[prefix].push_back({map_it->first, codepoint});
    }

    // Convert each line of codepoints into glyph line
    for (const auto& cp_line : cp_lines) {
        // Format prefix into 4-digit hex label
        char hex_label[5] = "\0";
        snprintf(hex_label, 5, "%04X", cp_line.first);

        // Pad vector of glyph indexes with missing slots
        std::vector<int> slots(line_length_, -1);
        for (const auto& [index, cp] : cp_line.second) {
            slots[cp % line_length_] = index;
        }

        glyph_lines.emplace_back(GlyphLine{hex_label, true, slots});
    }

    // All glyphs are encoded, nothing more to do.
    if (map_it == print_map_.end()) {
        return glyph_lines;
    }

    // Add unencoded glyphs as a running sequence
    for (size_t i = 0; map_it != print_map_.end();) {
        auto range_end = std::min(print_map_.end(), map_it + line_length_);

        // Extract glyph indexes
        std::vector<int> indexes;
        std::transform(
            map_it, range_end, std::back_inserter(indexes),
            [](const PrintGlyphVec::value_type& p) { return p.first; });
        glyph_lines.emplace_back(GlyphLine{std::to_string(i), false, indexes});

        map_it = range_end;
        i += line_length_;
    }

    return glyph_lines;
}

void FullDisplayPrinter::paginate(double char_area_height, double pointsize,
                                  double extravspace) {
    int max_lines = static_cast<int>(
        std::floor(char_area_height / (extravspace + pointsize)));
    max_lines = std::max(max_lines, 1);

    auto first_unencoded = std::find_if(
        glyph_lines_.begin(), glyph_lines_.end(),
        [](const auto& glyph_line) { return !glyph_line.encoded; });
    int divider_position = first_unencoded - glyph_lines_.begin();

    bool has_encoded_glyphs = (first_unencoded != glyph_lines_.begin());
    bool has_unencoded_glyphs = (first_unencoded != glyph_lines_.end());

    // Check if the divider between encoded and unencoded glyphs forces putting
    // less lines on a page.
    double divider_height =
        (line_length_ <= 10)
            ? extravspace_
            : extravspace_ + page_title_height_ + top_code_area_height_;
    // How many lines are pushed to the next page by the divider.
    int divider_pushes_lines =
        std::ceil((max_lines * (extravspace + pointsize) + divider_height -
                   char_area_height) /
                  (extravspace + pointsize));
    divider_pushes_lines = std::max(divider_pushes_lines, 0);

    // Check if the divider is present and doesn't fall on the page break.
    bool divider_needed = has_encoded_glyphs && has_unencoded_glyphs &&
                          (divider_position % max_lines != 0);
    if (!divider_needed) {
        divider_pushes_lines = 0;
    }

    int num_pages =
        glyph_lines_.empty()
            ? 1
            : ((glyph_lines_.size() + divider_pushes_lines - 1) / max_lines) +
                  1;
    glyph_line_pagination_ = {0};
    for (size_t i = 1; i < num_pages; ++i) {
        if (i * max_lines > divider_position) {
            // Shift unencoded lines if the divider pushes some lines onto the
            // next page.
            glyph_line_pagination_.push_back(i * max_lines -
                                             divider_pushes_lines);
        } else {
            glyph_line_pagination_.push_back(i * max_lines);
        }
    }
}

void FullDisplayPrinter::draw_glyphs_line(
    const Cairo::RefPtr<Cairo::Context>& cr, const GlyphLine& glyph_line,
    double y_start, double left_code_area_width, double pointsize) const {
    double extrahspace = pointsize / 3;
    Cairo::Rectangle slot{margin_, y_start, left_code_area_width, pointsize};

    cr->select_font_face("times", Cairo::FONT_SLANT_NORMAL,
                         Cairo::FONT_WEIGHT_BOLD);
    cr->set_font_size(page_title_height_);
    draw_centered_text(cr, slot, glyph_line.label);

    cr->set_font_face(font_rec_.face);
    cr->set_font_size(pointsize);

    for (size_t j = 0; j < glyph_line.indexes.size(); ++j) {
        int codepoint = glyph_line.indexes[j];
        if (codepoint == -1) {
            continue;
        }

        Cairo::Rectangle glyph_slot{margin_ + left_code_area_width +
                                        extrahspace +
                                        j * (extrahspace + pointsize),
                                    y_start, pointsize, pointsize};
        draw_centered_glyph(cr, glyph_slot, codepoint);
    }
}

void FullDisplayPrinter::draw_labels(const Cairo::RefPtr<Cairo::Context>& cr,
                                     double y_start, bool hex_labels) const {
    static const std::vector<std::string> slot_labels_hex = {
        "0", "1", "2", "3", "4", "5", "6", "7",
        "8", "9", "A", "B", "C", "D", "E", "F"};
    static const std::vector<std::string> slot_labels_dec = {
        "0",  "1",  "2",  "3",  "4",  "5",  "6",  "7",  "8",  "9",
        "10", "11", "12", "13", "14", "15", "16", "17", "18", "19"};
    const std::vector<std::string>& slot_labels =
        hex_labels ? slot_labels_hex : slot_labels_dec;

    cr->select_font_face("times", Cairo::FONT_SLANT_NORMAL,
                         Cairo::FONT_WEIGHT_BOLD);
    cr->set_font_size(page_title_height_);
    for (size_t i = 0; i < line_length_; ++i) {
        Cairo::Rectangle slot{margin_ + left_code_area_width_ + extrahspace_ +
                                  i * (extrahspace_ + pointsize_),
                              y_start, pointsize_, top_code_area_height_};
        draw_centered_text(cr, slot, slot_labels[i]);
    }
}

void FullDisplayPrinter::draw_page(size_t page_number,
                                   const PageContext* context) {
    auto* cairo_ctx = dynamic_cast<const CairoContext*>(context);
    if (!cairo_ctx) {
        std::cerr << "Invalid page context passed to FullDisplayPrinter"
                  << std::endl;
        return;
    }

    auto cr = cairo_ctx->cr_;

    std::string title =
        std::string("Font Display for ") + font_rec_.props.full_name;
    init_document(cr, printable_area_, title, top_margin_);

    cr->set_source_rgb(0, 0, 0);

    auto start_line_it = glyph_lines_.begin();
    auto end_line_it = start_line_it;

    // Compute the range of lines to draw for the given page number.
    if (!glyph_line_pagination_.empty()) {
        int page_nr = std::clamp((int)page_number, 0,
                                 (int)glyph_line_pagination_.size() - 1);

        start_line_it += glyph_line_pagination_[page_nr];
        end_line_it =
            (page_nr == glyph_line_pagination_.size() - 1)
                ? glyph_lines_.end()
                : glyph_lines_.begin() + glyph_line_pagination_[page_nr + 1];
    }

    // The slot labels for encoded glyphs are hexadecimals, and for unencoded
    // glyphs are decimal numbers. For empty font we use hexadecimals too.
    bool hex_labels = (glyph_lines_.empty() || start_line_it->encoded);
    draw_labels(cr, top_margin_, hex_labels);

    double y_start = top_margin_ + top_code_area_height_ + extravspace_;

    for (auto line_it = start_line_it; line_it != end_line_it; ++line_it) {
        // Draw a ruler between encoded and unencoded glyphs, if necessary.
        if ((line_it != start_line_it) && !line_it->encoded &&
            std::prev(line_it)->encoded) {
            Cairo::Rectangle line_slot{
                margin_ + left_code_area_width_ + extrahspace_, y_start,
                line_length_ * (extrahspace_ + pointsize_) - extrahspace_, 0};

            draw_rule(cr, line_slot, y_start, true);

            // In longer lines redraw the labels as decimal numbers to avoid
            // confusion with the hex labels above.
            if (line_length_ > 10) {
                y_start += page_title_height_;
                draw_labels(cr, y_start, false);
                y_start += top_code_area_height_;
            }

            // This provides a vertical shift after we have drawn a ruler and
            // the labels between encoded and unencoded glyphs.
            y_start += extravspace_;
        }

        draw_glyphs_line(cr, *line_it, y_start, left_code_area_width_,
                         pointsize_);

        y_start += (extravspace_ + pointsize_);
    }
}

//////////////////////////////////////////////////////////////////////////////
//                            SampleTextPrinter                             //
//////////////////////////////////////////////////////////////////////////////

SampleTextPrinter::SampleTextPrinter(std::shared_ptr<LayoutContext> context,
                                     const Cairo::RefPtr<Cairo::Context>& cr,
                                     const Cairo::Rectangle& printable_area,
                                     const CairoFontList& cairo_list,
                                     const std::string& sample_text, Tag script,
                                     Tag lang,
                                     const std::map<Tag, bool>& features)
    : CairoPrinterBase(printable_area),
      context_(context),
      cairo_list_(cairo_list),
      sample_text_(sample_text),
      script_(script),
      lang_(lang),
      features_(features) {
    calculate_layout(cr, printable_area, sample_text_);
    paginate(printable_area.height - top_margin_);
}

void SampleTextPrinter::draw_page(size_t page_number,
                                  const PageContext* context) {
    auto* cairo_ctx = dynamic_cast<const CairoContext*>(context);
    if (!cairo_ctx) {
        std::cerr << "Invalid page context passed to FullDisplayPrinter"
                  << std::endl;
        return;
    }

    auto cr = cairo_ctx->cr_;

    std::string font_name = cairo_list_[0].props.full_name;
    std::string title = (cairo_list_.size() == 1)
                            ? std::string("Sample Text from ") + font_name
                            : "Sample Text";
    init_document(cr, printable_area_, title, top_margin_);

    // Check page number
    if (page_number >= pagination_list_.size()) return;

    // Print sample text in black
    cr->set_source_rgb(0, 0, 0);

    // TODO(iorsh): Consider the baseline instead of height
    auto start_line_it = full_layout_.begin() + pagination_list_[page_number];
    auto end_line_it =
        (page_number == pagination_list_.size() - 1)
            ? full_layout_.end()
            : full_layout_.begin() + pagination_list_[page_number + 1];

    double y_start = top_margin_;
    for (auto line_it = start_line_it; line_it != end_line_it; ++line_it) {
        double height = line_it->second;
        y_start += height;
        draw_line(cr, line_it->first, printable_area_.width, y_start, script_,
                  lang_, features_);
    }
}

double SampleTextPrinter::calculate_height(
    const Cairo::RefPtr<Cairo::Context>& cr,
    const RichTextLineBuffer& line_buffer) {
    double height = 0;
    for (const auto& [text, font_idx, size] : line_buffer) {
        auto face = cairo_list_[font_idx].face;
        Cairo::FontExtents font_extents;
        cr->set_font_face(face);
        cr->set_font_size(size);
        cr->get_font_extents(font_extents);
        height = std::max(height, font_extents.height);
    }
    return height;
}

double SampleTextPrinter::calculate_advance(const CairoFontRec& font_rec,
                                            const std::string& text,
                                            double size) {
    auto face = font_rec.face;
    auto shaper = font_rec.shaper;
    const SplineFontProperties& default_sf_properties = font_rec.props;
    double hb_scale =
        default_sf_properties.ascent + default_sf_properties.descent;

    unichar_t* unitext = utf82u_copy(text.c_str());
    // Copy zero-terminated array into vector
    std::vector<unichar_t> uni_buf(unitext, unitext + u_strlen(unitext) + 1);
    free(unitext);

    std::vector<MetricsCore> metrics = shaper->apply_features(
        uni_buf, features_, script_, lang_, false, false);
    // Remove auxiliary trailing element added for legacy C consumers
    metrics.pop_back();
    if (metrics.empty()) return 0;

    double seg_advance =
        size * (metrics.back().dx + metrics.back().dwidth) / hb_scale;
    return seg_advance;
}

void SampleTextPrinter::calculate_layout(
    const Cairo::RefPtr<Cairo::Context>& cr,
    const Cairo::Rectangle& printable_area, const std::string& sample_text) {
    full_layout_.clear();

    setup_context(cr);

    std::istringstream stream(sample_text);
    ParsedRichText parsed_text = parse_xml_stream(stream);

    // Buffer of text blocks for a single line of output
    RichTextLineBuffer line_buffer;
    double line_buffer_width = 0;

    for (const auto& [current_tags, raw_text] : parsed_text) {
        if (current_tags.size() >= 2 && current_tags[1] == "manifest") continue;

        std::vector<ParsedTag> parsed_tags;
        for (const std::string& tag : current_tags) {
            parsed_tags.emplace_back(parse_tag(tag));
        }

        // We expect the font names to be already resolved by font selector and
        // available.
        size_t font_idx = get_font_index(parsed_tags);
        Cairo::RefPtr<Cairo::FtFontFace> font_face = cairo_list_[font_idx].face;
        double font_size = get_size(parsed_tags);
        cr->set_font_face(font_face);
        cr->set_font_size(font_size);

        // Unescape glyph names
        char* unescaped = context_->escaped_input_string_to_utf8(
            cairo_list_[font_idx].sf, raw_text.c_str());
        const std::string text(unescaped);
        free(unescaped);

        // Iterator inside the currently processed block, which can be broken at
        // word boundaries.
        std::string::const_iterator space_it = text.begin();

        // Iterator which keeps the beginning of the current block, which can
        // differ from text.begin() if a part of text has already fiiled a line
        // and went to output.
        std::string::const_iterator subblock_start = text.begin();

        // The end of the largest printable subblock, which can be printed
        // without overflow. To prevent infinite loop, we must output at least
        // some text on each line.
        std::string::const_iterator subblock_break = text.begin();

        do {
            space_it =
                std::find_if(++space_it, text.end(),
                             [](unsigned char c) { return std::isspace(c); });
            std::string subblock(subblock_start, space_it);

            double subblock_advance =
                calculate_advance(cairo_list_[font_idx], subblock, font_size);

            // When to continue filling the current line buffer:
            //  * The buffer doesn't end with user linebreak and...
            //  * The line buffer is empty - we always want to output something,
            //    so the first subblock always goes into empty buffer, even if
            //    it's too long.
            //  * The new subblock is short enough, so it still fits the page
            //    width together with the buffer contents.
            bool continue_filling_buffer =
                (*subblock_break != '\n') &&
                ((line_buffer.empty() && subblock_start == subblock_break) ||
                 (line_buffer_width + subblock_advance) < printable_area.width);

            if (continue_filling_buffer) {
                subblock_break = space_it;
                continue;
            } else {
                // This subblock exceeds the page width, we should output the
                // current buffer and start a new line
                std::string printable_subblock(subblock_start, subblock_break);
                line_buffer.emplace_back(printable_subblock, font_idx,
                                         font_size);

                double line_height = calculate_height(cr, line_buffer);
                full_layout_.emplace_back(line_buffer, line_height);

                line_buffer.clear();
                line_buffer_width = 0;

                // The line break consumes all the whitespace that was at the
                // breaking position
                subblock_break = std::find_if_not(
                    ++subblock_break, text.end(), [](unsigned char c) {
                        return std::isspace(c) && c != '\n';
                    });
                subblock_start = space_it = subblock_break;
            }
        } while (space_it != text.end());

        std::string printable_subblock(subblock_start, text.end());
        double block_advance = calculate_advance(cairo_list_[font_idx],
                                                 printable_subblock, font_size);

        line_buffer.emplace_back(std::string(subblock_start, text.end()),
                                 font_idx, font_size);
        line_buffer_width += block_advance;
    }

    // Collect leftovers from the end of text sample.
    double line_height = calculate_height(cr, line_buffer);
    full_layout_.emplace_back(line_buffer, line_height);
}

void SampleTextPrinter::paginate(double layout_height) {
    pagination_list_ = {0};
    double block_height = 0;
    for (size_t i = 0; i < full_layout_.size(); ++i) {
        double line_height = full_layout_[i].second;
        if ((block_height > 0) &&
            (block_height + line_height > layout_height)) {
            // This line starts a new page
            pagination_list_.push_back(i);
            block_height = 0;
        }
        block_height += line_height;
    }
}

void SampleTextPrinter::draw_line(const Cairo::RefPtr<Cairo::Context>& cr,
                                  const RichTextLineBuffer& line_buffer,
                                  double width, double y_baseline, Tag script,
                                  Tag lang,
                                  const std::map<Tag, bool>& features) {
    // Perform the actual text drawing
    const SplineFontProperties& default_sf_properties = cairo_list_[0].props;
    double hb_scale =
        default_sf_properties.ascent + default_sf_properties.descent;
    SplineChar* first_char = nullptr;
    bool rtl = false;
    double x = 0;

    for (const auto& [text, font_idx, size] : line_buffer) {
        auto face = cairo_list_[font_idx].face;
        auto shaper = cairo_list_[font_idx].shaper;

        unichar_t* unitext = utf82u_copy(text.c_str());
        // Copy zero-terminated array into vector
        std::vector<unichar_t> uni_buf(unitext,
                                       unitext + u_strlen(unitext) + 1);
        free(unitext);

        std::vector<MetricsCore> metrics = shaper->apply_features(
            uni_buf, features, script, lang, false, false);
        // Remove auxiliary trailing element added for legacy C consumers
        metrics.pop_back();
        if (metrics.empty()) continue;

        // For RTL lines, start x at the right edge and move left.
        // For LTR lines, start at 0 and move right.
        if (!first_char && uni_buf[0] > 0) {
            first_char = context_->get_char(cairo_list_[font_idx].sf,
                                            uni_buf[0], nullptr);
            rtl = first_char != nullptr && context_->char_is_rtl(first_char);
            if (rtl) {
                x = width;
            }
        }

        double seg_advance =
            size * (metrics.back().dx + metrics.back().dwidth) / hb_scale;

        // For RTL lines, allocate [x - seg_advance, x) for this segment.
        double seg_origin = rtl ? (x - seg_advance) : x;

        std::vector<Cairo::Glyph> cairo_glyphs;
        // HarfBuzz metrics always run left-to-right, in RTL text the glyph
        // order is reversed.
        for (const auto& m : metrics) {
            double x_offset = seg_origin + size * (m.dx + m.xoff) / hb_scale;
            double y_offset = y_baseline + size * (m.dy - m.yoff) / hb_scale;
            Cairo::Glyph cairo_glyph{m.codepoint, x_offset, y_offset};
            cairo_glyphs.push_back(cairo_glyph);
        }

        cr->set_font_face(face);
        cr->set_font_size(size);

        cr->move_to(seg_origin, y_baseline);
        // TODO(iorsh): Use Cairo::Context::show_text_glyphs() to embed original
        // text information into PDF.
        cr->show_glyphs(cairo_glyphs);

        if (rtl) {
            x -= seg_advance;
        } else {
            x += seg_advance;
        }
    }
}

size_t SampleTextPrinter::get_font_index(
    const std::vector<ParsedTag>& parsed_tags) const {
    std::string font_name;
    for (const auto& [tag_name, tag_value] : parsed_tags) {
        if (tag_name == "font") {
            font_name = tag_value;
            break;
        }
    }
    auto font_rec = std::find_if(cairo_list_.begin(), cairo_list_.end(),
                                 [&font_name](const auto& font) {
                                     return font.props.full_name == font_name;
                                 });
    size_t font_idx = 0;  // Fallback to the default face if not found
    if (font_rec == cairo_list_.end()) {
        std::cerr << "Font not found for tag: " << font_name << std::endl;
    } else {
        font_idx = std::distance(cairo_list_.begin(), font_rec);
    }
    return font_idx;
}

double SampleTextPrinter::get_size(
    const std::vector<ParsedTag>& parsed_tags) const {
    double size = 36.0;
    for (const auto& [tag_name, tag_value] : parsed_tags) {
        double result{};

        if (tag_name == "size" &&
            std::sscanf(tag_value.c_str(), "%lf", &result) == 1) {
            size = result;
        }
    }
    return size;
}

//////////////////////////////////////////////////////////////////////////////
//                               CairoPainter                               //
//////////////////////////////////////////////////////////////////////////////

PrintGlyphVec build_glyph_map(SplineCharTTFMap* ttf_map);
std::shared_ptr<shapers::IShaper> create_shaper(
    SplineFont* sf, std::shared_ptr<LayoutContext> context);

CairoPainter::CairoPainter(std::shared_ptr<LayoutContext> context)
    : context_(context) {
    cairo_list_ = create_cairo_list();

    build_and_order_print_map();
}

void CairoPainter::activate_full_glyph_printer(
    const Cairo::Rectangle& printable_area, const std::string& scaling_option) {
    active_printer_ = std::make_unique<FullGlyphPrinter>(
        context_, printable_area, print_map_, cairo_list_[0], scaling_option);
}

void CairoPainter::activate_full_display_printer(
    const Cairo::Rectangle& printable_area, double pointsize) {
    active_printer_ = std::make_unique<FullDisplayPrinter>(
        context_, printable_area, print_map_, cairo_list_[0], pointsize);
}

void CairoPainter::activate_multisize_printer(
    const Cairo::RefPtr<Cairo::Context>& cr,
    const Cairo::Rectangle& printable_area,
    const std::vector<double>& pointsizes) {
    active_printer_ = std::make_unique<MultiSizePrinter>(
        cr, printable_area, print_map_, cairo_list_[0], pointsizes);
}

void CairoPainter::activate_sample_text_printer(
    const Cairo::RefPtr<Cairo::Context>& cr,
    const Cairo::Rectangle& printable_area, const std::string& sample_text,
    Tag script, Tag lang, const std::map<Tag, bool>& features) {
    active_printer_ = std::make_unique<SampleTextPrinter>(
        context_, cr, printable_area, cairo_list_, sample_text, script, lang,
        features);
}

CairoFontList CairoPainter::create_cairo_list() {
    SplineFont* current_sf = context_->sf;
    SplineFont** open_sfs = context_->collect_fonts(current_sf);
    SplineFontProperties* sf_properties = nullptr;
    std::shared_ptr<shapers::IShaper> shaper;

    CairoFontList font_list;

    // By convention, the first element is the default font
    sf_properties = toCPP(SFGetProperties(current_sf));
    auto [ft_face, freetype_context] = create_cairo_face(current_sf);
    shaper = create_shaper(current_sf, context_);
    font_list.push_back(CairoFontRec{*sf_properties, ft_face, shaper,
                                     current_sf, freetype_context});
    delete sf_properties;

    if (open_sfs) {
        for (SplineFont** sf_it = open_sfs; *sf_it != nullptr; ++sf_it) {
            sf_properties = toCPP(SFGetProperties(*sf_it));
            std::tie(ft_face, freetype_context) = create_cairo_face(*sf_it);
            shaper = create_shaper(*sf_it, context_);
            font_list.push_back(CairoFontRec{*sf_properties, ft_face, shaper,
                                             *sf_it, freetype_context});
            delete sf_properties;
        }
    }

    // Generate unique full names in case of duplicates (e.g. multiple font
    // versions loaded together).
    std::map<std::string, int /*count*/> full_names;
    for (auto& font_rec : font_list) {
        std::string full_name = font_rec.props.full_name;
        int name_count = full_names[full_name]++;
        if (name_count > 0)
            font_rec.props.full_name +=
                " (" + std::to_string(name_count + 1) + ")";
    }

    free(open_sfs);
    return font_list;
}

void CairoPainter::build_and_order_print_map() {
    // TTF glyph indexes are populated when writing TTF, we can collect them now
    // right after the write and use for Cairo rendering.
    print_map_ = build_glyph_map(context_->make_glyph_ttf_map(context_->sf));
    if (context_->fv) {
        SplineChar** selected = context_->get_selection(context_->fv);
        std::set<SplineChar*> selected_set;
        for (SplineChar** it = selected; *it != NULL; ++it) {
            selected_set.insert(*it);
        }
        free(selected);

        // When selection is not empty, keep only selected glyphs. When
        // selection is empty, keep all glyphs.
        if (!selected_set.empty()) {
            print_map_.erase(
                std::remove_if(print_map_.begin(), print_map_.end(),
                               [&selected_set](const auto& p) {
                                   return selected_set.count(p.second) == 0;
                               }),
                print_map_.end());
        }
    }

    // Sort encoded glyphs first, unenecoded glyphs second.
    std::sort(
        print_map_.begin(), print_map_.end(),
        [this](const auto& a, const auto& b) {
            int a_unicode;
            int b_unicode;
            context_->get_encoding(a.second, &a_unicode, NULL);
            context_->get_encoding(b.second, &b_unicode, NULL);
            return (a_unicode == -1)
                       ? ((b_unicode == -1) ? (a.first < b.first) : false)
                       : ((b_unicode == -1) ? true : (a_unicode < b_unicode));
        });
}

static void set_surface_metadata(const Cairo::RefPtr<Cairo::Context>& cr,
                                 const std::string& title) {
    std::string author = GetAuthor();
    Cairo::RefPtr<Cairo::Surface> surface = cr->get_target();
    cairo_surface_t* c_surface = static_cast<cairo_surface_t*>(surface->cobj());

    Cairo::RefPtr<Cairo::PdfSurface> pdf_surface =
        Cairo::RefPtr<Cairo::PdfSurface>::cast_dynamic(surface);
    if (pdf_surface) {
        cairo_pdf_surface_set_metadata(c_surface, CAIRO_PDF_METADATA_TITLE,
                                       title.c_str());
        cairo_pdf_surface_set_metadata(c_surface, CAIRO_PDF_METADATA_AUTHOR,
                                       author.c_str());
        cairo_pdf_surface_set_metadata(c_surface, CAIRO_PDF_METADATA_CREATOR,
                                       "FontForge");
    }
    Cairo::RefPtr<Cairo::PsSurface> ps_surface =
        Cairo::RefPtr<Cairo::PsSurface>::cast_dynamic(surface);
    if (ps_surface) {
        cairo_ps_surface_dsc_comment(c_surface, ("%%Title: " + title).c_str());
        cairo_ps_surface_dsc_comment(c_surface, "%%Creator: FontForge");
        cairo_ps_surface_dsc_comment(c_surface, ("%%For: " + author).c_str());
    }
}

std::pair<Cairo::RefPtr<Cairo::FtFontFace>, std::shared_ptr<FTC>>
create_cairo_face(SplineFont* sf) {
    FTC* ftc = (FTC*)_FreeTypeFontContext(sf, NULL, NULL, ly_fore, ff_ttf,
                                          ttf_flag_otmode, NULL);
    std::shared_ptr<FTC> context(ftc, &FreeTypeFreeContext);
    FT_Face face = ftc->face;

    return {Cairo::FtFontFace::create(face, 0), context};
}

std::shared_ptr<shapers::IShaper> create_shaper(
    SplineFont* sf, std::shared_ptr<LayoutContext> context) {
    auto shaper_context =
        std::shared_ptr<ShaperContext>(context->make_shaper_context(), &free);
    shaper_context->sf = sf;
    return shapers::Factory(shaper_context);
}

PrintGlyphVec build_glyph_map(SplineCharTTFMap* ttf_map) {
    // Build map of TTF codepoints
    PrintGlyphVec print_map;
    for (SplineCharTTFMap* entry = ttf_map; entry->glyph != NULL; ++entry) {
        print_map.emplace_back(entry->ttf_glyph, entry->glyph);
    }
    free(ttf_map);
    return print_map;
}

void setup_context(const Cairo::RefPtr<Cairo::Context>& cr) {
    // To ensure faithful preview, the rendering must be identical on all
    // devices and all resolutions. This requires disabling of font metrics
    // rounding.
    Cairo::FontOptions font_options;
    font_options.set_hint_metrics(Cairo::HintMetrics::HINT_METRICS_OFF);
    cr->set_font_options(font_options);
}

void init_document(const Cairo::RefPtr<Cairo::Context>& cr,
                   const Cairo::Rectangle& printable_area,
                   const std::string& document_title, double top_margin) {
    set_surface_metadata(cr, document_title);
    setup_context(cr);

    cr->translate(printable_area.x, printable_area.y);

    // White background
    cr->set_source_rgb(1, 1, 1);
    cr->paint();

    // Set title
    cr->set_source_rgb(0, 0, 0);
    cr->select_font_face("times", Cairo::FONT_SLANT_NORMAL,
                         Cairo::FONT_WEIGHT_BOLD);
    cr->set_font_size(page_title_height_);
    draw_centered_text(cr, {0, 0, printable_area.width, top_margin},
                       document_title);
}

// Draw a line across the box, at the specified horizontal or vertical position.
// TODO(iorsh): Fix draw_rule() to draw a pixel-wide line on screen or bitmap,
// or a very thin line on a scalable surface (e.g. PDF, PS).
void draw_rule(const Cairo::RefPtr<Cairo::Context>& cr,
               const Cairo::Rectangle& box, double level, bool horizontal) {
    if (horizontal) {
        cr->move_to(box.x, level);
        cr->line_to(box.x + box.width, level);
    } else {
        cr->move_to(level, box.y);
        cr->line_to(level, box.y + box.height);
    }
    cr->stroke();
}

void draw_centered_text(const Cairo::RefPtr<Cairo::Context>& cr,
                        const Cairo::Rectangle& box, const std::string& text) {
    Cairo::FontExtents extents;
    cr->get_font_extents(extents);

    Cairo::TextExtents text_extents;
    cr->get_text_extents(text, text_extents);

    // The text is aligned vertically so that its ascent and descent are
    // together centered around the box horizontal middle line. This ensures
    // that for multiple aligned boxes the text in them would also be aligned.
    cr->move_to(box.x + (box.width - text_extents.width) / 2,
                box.y + (box.height + extents.ascent) / 2);
    cr->show_text(text);
}

void draw_centered_glyph(const Cairo::RefPtr<Cairo::Context>& cr,
                         const Cairo::Rectangle& box,
                         unsigned long glyph_index) {
    Cairo::FontExtents extents;
    cr->get_font_extents(extents);

    Cairo::Glyph glyph{glyph_index, 0.0, 0.0};
    Cairo::TextExtents text_extents;
    cr->get_glyph_extents({glyph}, text_extents);

    // The text is aligned vertically so that its ascent and descent are
    // together centered around the box horizontal middle line. This ensures
    // that for multiple aligned boxes the text in them would also be aligned.
    glyph.x = box.x + (box.width - text_extents.width) / 2;
    glyph.y = box.y + (box.height + extents.ascent) / 2;
    cr->show_glyphs({glyph});
}

}  // namespace ff::layout
