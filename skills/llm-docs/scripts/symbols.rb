# frozen_string_literal: true

require 'json'
require 'ripper'

class SymbolParser < Ripper::SexpBuilderPP
  attr_reader :diagnostic

  def initialize(text, path)
    super
    @starts = []
  end

  def on_kw(word)
    expected_state = case word
                     when 'class' then Ripper::EXPR_CLASS
                     when 'def' then Ripper::EXPR_FNAME
                     when 'module' then Ripper::EXPR_BEG
                     end
    @starts << lineno if expected_state && expected_state == state
    super
  end

  # Keep the declarer's starting line even if its name is on a later line.
  %i[class module sclass def defs].each do |event|
    define_method("on_#{event}") { |*args| super(*args) << @starts.pop }
  end

  def on_parse_error(message)
    @diagnostic ||= [lineno, column + 1, message]
  end
end

def constant(node)
  case node[0]
  when :const_ref, :var_ref
    node[1][1] if node[1][0] == :@const
  when :top_const_ref
    "::#{node[1][1]}"
  when :const_path_ref
    parent = constant(node[1])
    "#{parent}::#{node[2][1]}" if parent
  end
end

def qualified(scope, name)
  return name.delete_prefix('::') if name.start_with?('::')
  scope ? "#{scope}::#{name}" : name
end

def receiver(node, scope)
  if node[0] == :var_ref && node[1][0] == :@kw && node[1][1] == 'self'
    return scope || 'self'
  end
  name = constant(node)
  return unless name

  # A class referring to its own unqualified constant keeps its current name.
  return scope if scope && name == scope.split('::').last
  qualified(scope, name)
end

def declarations(node, path, rows, scope = nil, singleton = false)
  return unless node.is_a?(Array)

  case node[0]
  when :class, :module
    name = constant(node[1])
    return unless name

    owner = qualified(scope, name)
    rows << [node[0].to_s, owner, path, node.last]
    declarations(node[2], path, rows, scope, singleton) if node[0] == :class
    declarations(node[-2], path, rows, owner)
  when :sclass
    owner = receiver(node[1], scope)
    declarations(node[-2], path, rows, owner, true) if owner
  when :def
    token = node[1]
    separator = singleton ? '.' : '#'
    name = scope ? "#{scope}#{separator}#{token[1]}" : token[1]
    rows << [scope ? 'method' : 'function', name, path, node.last]
    declarations(node[2], path, rows, scope, singleton)
    declarations(node[-2], path, rows, scope, singleton)
  when :defs
    owner = receiver(node[1], scope)
    token = node[3]
    rows << ['method', "#{owner}.#{token[1]}", path, node.last] if owner
    declarations(node[4], path, rows, scope, singleton)
    declarations(node[-2], path, rows, scope, singleton)
  else
    node.each { |child| declarations(child, path, rows, scope, singleton) }
  end
end

rows = []
JSON.parse(STDIN.read).each do |path, text|
  parser = SymbolParser.new(text, path)
  tree = parser.parse
  if parser.error? || !tree
    line, column, message = parser.diagnostic || [parser.lineno, parser.column + 1, 'invalid input']
    abort "#{path}:#{line}:#{column}: Ruby syntax error: #{message}"
  end
  declarations(tree, path, rows)
end
puts JSON.generate(version: RUBY_VERSION, declarations: rows)
