-- Each input code block contains one complete Markdown document.
function CodeBlock(block)
  local found = {}
  local function add(kind, value)
    if value ~= '' then
      table.insert(found, pandoc.CodeBlock(value, pandoc.Attr('', {kind})))
    end
  end
  local function anchor(node) add('anchor', node.identifier or '') end
  local function raw(node)
    if node.format == 'html' then add('html', node.text) end
  end
  local function tasks(list)
    for _, item in ipairs(list.content) do
      local first = item[1]
      local marker = first and (first.tag == 'Plain' or first.tag == 'Para')
        and first.content[1] and first.content[1].text
      if marker == '☒' or marker == '☐' then
        local title, accept, evidence
        for _, part in ipairs(item) do
          if part.tag == 'Plain' or part.tag == 'Para' then
            local line = pandoc.List()
            local function check_line()
              local text = pandoc.utils.stringify(line)
              if not title then
                title = '- [' .. (marker == '☒' and 'x' or ' ') .. ']' .. text:sub(#marker + 1)
              else
                accept = accept or text:match('^Accept:%s*%S')
                evidence = evidence or text:match('^Evidence:%s*%S')
              end
              line = pandoc.List()
            end
            for _, inline in ipairs(part.content) do
              if inline.tag == 'SoftBreak' or inline.tag == 'LineBreak' then
                check_line()
              else
                line:insert(inline)
              end
            end
            check_line()
          end
        end
        if not accept then add('task-issue', 'missing Accept: ' .. title) end
        if marker == '☒' and not evidence then add('task-issue', 'missing Evidence: ' .. title) end
      end
    end
  end
  local doc = pandoc.read(block.text, 'gfm+raw_html')
  if block.classes:includes('quotes') then
    local headings, levels = {}, {}
    for i, part in ipairs(doc.blocks) do
      if part.tag == 'Header' then
        while #levels > 0 and levels[#levels] >= part.level do
          table.remove(levels)
          table.remove(headings)
        end
        table.insert(levels, part.level)
        table.insert(headings, pandoc.utils.stringify(part.content))
      elseif part.tag == 'BlockQuote' and i > 1 then
        local prev = doc.blocks[i - 1]
        local html = prev.tag == 'RawBlock' and prev.format == 'html' and prev.text or ''
        if prev.tag == 'Para' or prev.tag == 'Plain' then
          for _, inline in ipairs(prev.content) do
            if inline.tag ~= 'RawInline' or inline.format ~= 'html' then
              html = ''
              break
            end
            html = html .. inline.text
          end
        end
        if html:match('^%s*<a%s+[^>]+></a>%s*$') then
          add('quote', pandoc.json.encode({headings, html, pandoc.utils.stringify(part.content)}))
        end
      end
    end
  end
  doc:walk {
    Link = function(node) add('link', node.target) end,
    Image = function(node) add('link', node.src) end,
    Header = anchor, Div = anchor, Span = anchor, CodeBlock = anchor,
    RawInline = raw, RawBlock = raw,
    BulletList = block.classes:includes('todo') and tasks or nil,
  }
  return pandoc.Div(found)
end
