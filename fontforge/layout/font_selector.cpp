/* Copyright 2026 Maxim Iorsh <iorsh@users.sourceforge.net>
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

#include "font_selector.hpp"

#include <algorithm>
#include <cmath>
#include <iostream>
#include <regex>
#include <set>
#include <sstream>
#include <stack>

#include <libxml/tree.h>

namespace ff::layout {

static std::string weight_to_name(int16_t weight) {
    static const std::map<int16_t, std::string> weight_to_name_ = {
        {100, "thin"},    {200, "extra-light"}, {300, "light"},
        {400, "regular"}, {500, "medium"},      {600, "semi-bold"},
        {700, "bold"},    {800, "extra-bold"},  {900, "black"}};
    auto it = weight_to_name_.find(weight);
    if (it != weight_to_name_.end()) {
        return it->second;
    }
    return std::to_string(weight);
}

static const std::map<std::string, int16_t> name_to_weight = {
    {"thin", 100},    {"extra-light", 200}, {"light", 300},
    {"regular", 400}, {"medium", 500},      {"semi-bold", 600},
    {"bold", 700},    {"extra-bold", 800},  {"black", 900}};

static std::string stretch_to_name(int16_t stretch) {
    static const std::map<int16_t, std::string> stretch_to_name_ = {
        {1, "ultra-condensed"}, {2, "extra-condensed"}, {3, "condensed"},
        {4, "semi-condensed"},  {5, "normal"},          {6, "semi-expanded"},
        {7, "expanded"},        {8, "extra-expanded"},  {9, "ultra-expanded"}};
    auto it = stretch_to_name_.find(stretch);
    if (it != stretch_to_name_.end()) {
        return it->second;
    }
    return std::to_string(stretch);
}

static const std::map<std::string, int16_t> name_to_stretch = {
    {"ultra-condensed", 1}, {"extra-condensed", 2}, {"condensed", 3},
    {"semi-condensed", 4},  {"normal", 5},          {"semi-expanded", 6},
    {"expanded", 7},        {"extra-expanded", 8},  {"ultra-expanded", 9}};

xmlNodePtr RichTextFontSelector::xml_manifest() const {
    xmlNodePtr manifest_node = xmlNewNode(NULL, BAD_CAST "manifest");
    bool default_face_written = false;

    for (const auto& properties : properties_list_) {
        xmlNodePtr font_node =
            xmlNewChild(manifest_node, NULL, BAD_CAST "font", NULL);

        xmlNewProp(font_node, BAD_CAST "key",
                   BAD_CAST properties.full_name.c_str());
        if (!default_face_written)
            xmlNewProp(font_node, BAD_CAST "default", BAD_CAST "true");
        default_face_written = true;

        xmlNewChild(font_node, NULL, BAD_CAST "family",
                    BAD_CAST properties.family_name.c_str());
        xmlNewChild(font_node, NULL, BAD_CAST "name",
                    BAD_CAST properties.full_name.c_str());
        if (properties.os2_weight >= 0) {
            xmlNewChild(font_node, NULL, BAD_CAST "weight",
                        BAD_CAST weight_to_name(properties.os2_weight).c_str());
        }
        if (properties.os2_width >= 0) {
            xmlNewChild(font_node, NULL, BAD_CAST "stretch",
                        BAD_CAST stretch_to_name(properties.os2_width).c_str());
        }
        if (properties.italic) {
            xmlNewChild(font_node, NULL, BAD_CAST "style", BAD_CAST "italic");
        }
    }
    return manifest_node;
}

std::string RichTextFontSelector::compose_sample_text_xml(
    const std::string& tagged_text) const {
    xmlNodePtr manifest_node = xml_manifest();
    xmlNodePtr normalized_xml = layout::normalize_text_buffer_dump(tagged_text);

    xmlNodePtr sample_text_node = xmlNewNode(NULL, BAD_CAST "ff-sample");
    xmlAddChild(sample_text_node, manifest_node);
    xmlAddChild(sample_text_node, normalized_xml);

    // Serialize xmlNodePtr to a buffer
    xmlBufferPtr buffer = xmlBufferCreate();
    xmlNodeDump(buffer, NULL, sample_text_node, 0, 0);
    std::string result((char*)buffer->content, buffer->use);
    xmlBufferFree(buffer);

    return result;
}

std::map<std::string, std::string> RichTextFontSelector::map_fonts(
    const std::vector<SplineFontProperties>& imported_fonts) const {
    std::map<std::string, std::string> font_mapping;

    // Force weight remapping for imported fonts. A possible case is when the
    // available fonts have weights e.g. 500, 700 and the imported fonts have
    // weights 300, 600. The weight 600 may be mapped to either 500 or 700, and
    // there is no guarantee about it. We shall match the weights manually
    // before proceeding further.
    std::set<int16_t> available_weights;
    for (const auto& properties : properties_list_) {
        if (properties.os2_weight >= 0) {
            available_weights.insert(properties.os2_weight);
        }
    }
    std::set<int16_t> imported_weights;
    for (const auto& properties : imported_fonts) {
        if (properties.os2_weight >= 0) {
            imported_weights.insert(properties.os2_weight);
        }
    }
    std::vector<SplineFontProperties> remapped_imported_fonts = imported_fonts;
    if (available_weights.size() > 1 && imported_weights.size() > 1) {
        // Remap imported weights to available weights using linear mapping.
        // It's a hack, but it should work in most cases.
        double k =
            (double)(*available_weights.rbegin() - *available_weights.begin()) /
            (*imported_weights.rbegin() - *imported_weights.begin());
        double b = *available_weights.begin() - k * (*imported_weights.begin());
        for (auto& properties : remapped_imported_fonts) {
            if (properties.os2_weight >= 0) {
                properties.os2_weight =
                    std::round(k * properties.os2_weight + b);
            }
        }
    }

    for (const auto& imported_font : remapped_imported_fonts) {
        // Find the face with properties closest to the desired properties.
        auto closest_face = std::min_element(
            properties_list_.begin(), properties_list_.end(),
            [&imported_font](const auto& a, const auto& b) {
                return imported_font.distance(a) < imported_font.distance(b);
            });
        font_mapping[imported_font.full_name] = closest_face->full_name;
    }
    return font_mapping;
}

// Determine the most appropriate font face for each text segment based on the
// HTML tags which apply to it. Currently only <b> and <i> tags are supported,
// which are mapped to the closest available font face with the corresponding
// weight and style.
ParsedRichText RichTextFontSelector::remap_html_tags(
    const ParsedRichText& parsed) const {
    static const std::regex font_size_regex(
        R"-(font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)pt\b)-",
        std::regex_constants::icase);
    std::set<int16_t> available_weights;
    for (const auto& properties : properties_list_) {
        if (properties.os2_weight >= 0) {
            available_weights.insert(properties.os2_weight);
        }
    }

    ParsedRichText remapped;
    for (const auto& [tags, text] : parsed) {
        // Skip the <head> section, which contains styles and no actual text.
        if (std::any_of(tags.begin(), tags.end(), [](const ParsedTag& tag) {
                return tag.first == "head";
            })) {
            continue;
        }

        SplineFontProperties props;
        std::string point_size;
        for (const ParsedTag& tag : tags) {
            if (tag.first == "b")
                props.os2_weight = *available_weights.rbegin();
            else if (tag.first == "i")
                props.italic = true;

            std::smatch match;
            if (std::regex_search(tag.second, match, font_size_regex)) {
                point_size = match[1];
            }
        }
        // Absent bold tag is mapped to the lightest available weight.
        if (props.os2_weight == -1)
            props.os2_weight = *available_weights.begin();

        auto closest_face =
            std::min_element(properties_list_.begin(), properties_list_.end(),
                             [&props](const auto& a, const auto& b) {
                                 return props.distance(a) < props.distance(b);
                             });
        std::vector<ParsedTag> remapped_tags = {
            {"font", closest_face->full_name}};
        if (!point_size.empty()) {
            remapped_tags.emplace_back("size", point_size);
        }
        remapped.emplace_back(remapped_tags, text);
    }
    return remapped;
}

const std::string RichTextFontSelector::rich_text_mime_type =
    "application/vnd.fontforge.rich-text+xml";

// By convention, TextBuffer::Tag name may come in the format
// "tag_name|tag_value". This format should be dumped as <tag_name
// value="tag_value">.
xmlNodePtr dump_tag(xmlNodePtr parent, const std::string& tag_name,
                    bool opening) {
    std::string name, value;
    size_t delim = tag_name.find('|');
    if (delim != std::string::npos) {
        name = tag_name.substr(0, delim);
        value = tag_name.substr(delim + 1);
    } else {
        name = tag_name;
    }

    xmlNodePtr node = xmlNewChild(parent, NULL, BAD_CAST name.c_str(), NULL);
    if (!value.empty()) {
        xmlNewProp(node, BAD_CAST "value", BAD_CAST value.c_str());
    }
    return node;
}

xmlNodePtr normalize_text_buffer_dump(const std::string& dump) {
    std::string text, tag;
    std::istringstream input(dump);
    std::string unicode_buffer;
    xmlNodePtr body_node = xmlNewNode(NULL, BAD_CAST "body");
    xmlNodePtr current_node = body_node;

    // Gtk::TextBuffer doesn't enforce nested ranges, so the sequence
    // "aa<bold>bc<italic>dd</bold>efg</italic>hi" is perfectly valid. We will
    // use the tag stack to normalize opening and closing tags to follow XML
    // convention.
    std::stack<std::string> open_tags;

    while (std::getline(input, text, TAG_START) &&
           std::getline(input, tag, TAG_END)) {
        // Dump the text before the tag.
        xmlAddChild(current_node, xmlNewText(BAD_CAST text.c_str()));

        // Just dump the opening tag. All problems are resolved when we
        // encounter the closing tag.
        if (tag.size() == 0 || tag.front() != '/') {
            current_node = dump_tag(current_node, tag, true);
            open_tags.push(tag);
            continue;
        }

        // Close interleaved tags if there are any, before the pending closing
        // tag.
        std::stack<std::string> temporarily_closed_tags;

        // Try to close the tags in the reverse order of opening
        tag.erase(0, 1);  // Remove the leading '/'
        while (!open_tags.empty() && tag != open_tags.top()) {
            current_node = current_node->parent;
            temporarily_closed_tags.push(open_tags.top());
            open_tags.pop();
        }

        if (open_tags.empty()) {
            // Closing tag is conflicting with the open tags stack
            std::cerr << "TextBuffer corruption: closing tag " << tag
                      << " doesn't match any open tags." << std::endl;
        } else {
            // Closing tag correctly corresponds to the latest open tag
            current_node = current_node->parent;
            open_tags.pop();
        }

        // Reopen the tags which were temporarily closed to resolve
        // conflicts.
        while (!temporarily_closed_tags.empty()) {
            const std::string& tag_name = temporarily_closed_tags.top();
            current_node = dump_tag(current_node, tag_name, true);
            open_tags.push(tag_name);
            temporarily_closed_tags.pop();
        }
    }

    // Push back whatever text has left.
    xmlAddChild(current_node, xmlNewText(BAD_CAST text.c_str()));

    return body_node;
}

static ParsedRichText build_text_from_xml(xmlNodePtr body_node) {
    xmlNode* cur = body_node;
    std::vector<ParsedTag> tag_stack;
    ParsedRichText parsed_text;

    // Traverse the XML tree in depth-first order
    while (cur != NULL) {
        if (cur->type == XML_TEXT_NODE) {
            std::string text((const char*)cur->content);
            if (!text.empty()) {
                parsed_text.emplace_back(tag_stack, text);
            }
        } else if (cur->type == XML_ELEMENT_NODE) {
            if (cur->children != NULL) {
                xmlChar* value = xmlGetProp(cur, BAD_CAST "value");
                if (value != NULL) {
                    tag_stack.emplace_back((const char*)cur->name,
                                           (const char*)value);
                    xmlFree(value);
                } else {
                    // Keep style in HTML tags.
                    xmlChar* style = xmlGetProp(cur, BAD_CAST "style");
                    if (style != NULL) {
                        tag_stack.emplace_back((const char*)cur->name,
                                               (const char*)style);
                        xmlFree(style);
                    } else {
                        tag_stack.emplace_back((const char*)cur->name, "");
                    }
                }
                cur = cur->children;
                continue;
            }
        }

        if (cur->next != NULL) {
            cur = cur->next;
        } else {
            while (cur != NULL && cur != body_node) {
                cur = cur->parent;
                tag_stack.pop_back();
                if (cur != body_node && cur->next != NULL) {
                    cur = cur->next;
                    break;
                }
            }
            if (cur == body_node) {
                cur = NULL;
            }
        }
    }
    return parsed_text;
}

ParsedRichText parse_xml_stream(const std::string& sample_text_xml,
                                xmlNodePtr* manifest_node) {
    // We need XML_PARSE_NODICT option to let manifest_node outlive the document
    // tree and be freed later.
    xmlDocPtr doc = xmlReadDoc(BAD_CAST sample_text_xml.c_str(), NULL, NULL,
                               XML_PARSE_NODICT);
    xmlNodePtr root = xmlDocGetRootElement(doc);

    if (doc == NULL || root == NULL) {
        const xmlError* err = xmlGetLastError();
        if (err != NULL) {
            std::cerr << "Parse error at line " << err->line << ", col "
                      << err->int2 << ": " << err->message << std::endl;
        } else {
            std::cerr << "Unknown XML parsing error." << std::endl;
        }
        xmlFreeDoc(doc);
        return {};
    }

    if (manifest_node) {
        if (xmlStrcmp(root->name, BAD_CAST "ff-sample") != 0) {
            std::cerr << "Invalid XML root element: expected 'ff-sample', got '"
                      << root->name << "'" << std::endl;
            xmlFreeDoc(doc);
            return {};
        }
        if (root->children == NULL ||
            xmlStrcmp(root->children->name, BAD_CAST "manifest") != 0) {
            std::cerr << "Invalid manifest: expected 'manifest' as a first "
                         "child of 'ff-sample', got '"
                      << (root->children ? (char*)root->children->name : "NULL")
                      << "'. Possibly a result of pretty-printing."
                      << std::endl;
            xmlFreeDoc(doc);
            return {};
        }
        *manifest_node = root->children;
        // Keep the manifest node for further parsing, after the document is
        // freed.
        xmlUnlinkNode(*manifest_node);
        xmlSetTreeDoc(*manifest_node, NULL);
    }

    auto parsed_text = build_text_from_xml(root);
    xmlFreeDoc(doc);
    return parsed_text;
}

std::vector<SplineFontProperties> parse_manifest(xmlNodePtr manifest_node) {
    std::vector<SplineFontProperties> properties_list;

    for (xmlNodePtr font_node = manifest_node->children; font_node;
         font_node = font_node->next) {
        if (font_node->type != XML_ELEMENT_NODE ||
            !xmlStrEqual(font_node->name, BAD_CAST "font")) {
            continue;
        }

        xmlChar* default_attr = xmlGetProp(font_node, BAD_CAST "default");
        bool default_font = false;
        if (default_attr && xmlStrcmp(default_attr, BAD_CAST "true") == 0) {
            default_font = true;
        }
        xmlFree(default_attr);

        SplineFontProperties properties;
        for (xmlNodePtr child = font_node->children; child;
             child = child->next) {
            if (child->type != XML_ELEMENT_NODE) {
                continue;
            }
            std::string tag_name((const char*)child->name);
            xmlChar* content = xmlNodeGetContent(child);
            std::string tag_value((const char*)content);
            xmlFree(content);
            if (tag_name == "family") {
                properties.family_name = tag_value;
            } else if (tag_name == "name") {
                properties.full_name = tag_value;
            } else if (tag_name == "weight") {
                auto it = name_to_weight.find(tag_value);
                if (it != name_to_weight.end()) {
                    properties.os2_weight = it->second;
                }
            } else if (tag_name == "stretch") {
                auto it = name_to_stretch.find(tag_value);
                if (it != name_to_stretch.end()) {
                    properties.os2_width = it->second;
                }
            } else if (tag_name == "style" && tag_value == "italic") {
                properties.italic = true;
            }
        }

        if (default_font)
            properties_list.insert(properties_list.begin(), properties);
        else
            properties_list.push_back(properties);
    }
    xmlFreeNode(manifest_node);

    return properties_list;
}

ParsedRichText remap_font_names(
    const ParsedRichText& parsed,
    const std::map<std::string, std::string>& font_name_mapping) {
    ParsedRichText remapped = parsed;
    for (auto& [tags, text] : remapped) {
        for (ParsedTag& tag : tags) {
            if (tag.first == "font") {
                // Remap the font name in the tag, if a mapping exists.
                auto it = font_name_mapping.find(tag.second);
                if (it != font_name_mapping.end()) {
                    tag.second = it->second;
                }
            }
        }
    }
    return remapped;
}

layout::ParsedRichText collapse_html_spaces(
    const layout::ParsedRichText& input) {
    layout::ParsedRichText collapsed;
    bool in_space = false;
    bool prev_in_p = false;
    auto tag_is_p = [](const ParsedTag& tag) { return tag.first == "p"; };

    for (const auto& [tags, text] : input) {
        bool cur_in_p =
            std::find_if(tags.begin(), tags.end(), tag_is_p) != tags.end();
        bool new_paragraph = cur_in_p && !prev_in_p;
        prev_in_p = cur_in_p;

        std::string normalized_text;
        for (char ch : text) {
            if (std::isspace(static_cast<unsigned char>(ch))) {
                if (!in_space) {
                    normalized_text += ' ';
                    in_space = true;
                }
            } else {
                normalized_text += ch;
                in_space = false;
            }
        }

        if (new_paragraph && !collapsed.empty()) {
            normalized_text = '\n' + normalized_text;
        }
        if (!normalized_text.empty()) {
            collapsed.emplace_back(tags, normalized_text);
        }
    }

    return collapsed;
}

}  // namespace ff::layout
