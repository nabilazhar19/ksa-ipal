# encoding: UTF-8
# Tiruan kecil API SketchUp dan LayOut supaya plugin bisa diuji tanpa SketchUp. Bukan pengganti tes di SketchUp asli:
# yang diperiksa urutan panggilan, muka datar, benda tertutup, dan alur perintah.
require 'json'
require 'fileutils'

class Float; def mm; self / 25.4; end; end
class Integer; def mm; self / 25.4; end; end

module Geom
  class Vector3d
    attr_reader :x, :y, :z
    def initialize(x, y, z) = (@x, @y, @z = x.to_f, y.to_f, z.to_f)
    def *(o) = Vector3d.new(@y * o.z - @z * o.y, @z * o.x - @x * o.z, @x * o.y - @y * o.x)
    def dot(o) = @x * o.x + @y * o.y + @z * o.z
    def length = Math.sqrt(dot(self))
    def normalize! = (l = length; @x /= l; @y /= l; @z /= l; self)
    def reverse = Vector3d.new(-@x, -@y, -@z)
    def angle_between(o) = Math.acos((dot(o) / length / o.length).clamp(-1, 1))
  end
  class Point3d
    def to_a = a
    attr_reader :x, :y, :z
    def initialize(x, y, z) = (@x, @y, @z = x.to_f, y.to_f, z.to_f)
    def offset(v, l) = Point3d.new(@x + v.x / v.length * l, @y + v.y / v.length * l, @z + v.z / v.length * l)
    def a = [@x, @y, @z]
  end
  class Transformation
    attr_reader :o, :x, :y, :z
    def self.axes(o, x, y, z) = allocate.tap { |t| t.set(o, x, y, z) }
    def self.translation(_v) = allocate
    def set(o, x, y, z)
      raise 'sumbu tidak tegak lurus' if [x.dot(y), y.dot(z), x.dot(z)].any? { |v| v.abs > 0.01 }
      raise 'sumbu terbalik' if (x * y).dot(z) < 0.9
      @o, @x, @y, @z = o, x, y, z
    end
    def pakai(p) = Point3d.new(*(0..2).map { |i| @o.a[i] + p.x * [@x.x, @x.y, @x.z][i] + p.y * [@y.x, @y.y, @y.z][i] + p.z * [@z.x, @z.y, @z.z][i] })
  end
  class PolygonMesh
    attr_reader :poli
    def initialize(*) = @poli = []
    def add_polygon(p) = @poli << p
  end
  class Point2d
    attr_reader :x, :y
    def initialize(x, y) = (raise "titik rusak #{x} #{y}" unless x.finite? && y.finite?; @x, @y = x, y)
  end
  class Bounds2d
    def initialize(a, b) = (raise 'kotak terbalik' if b.x < a.x || b.y < a.y)
  end
  class Transformation2d; def self.rotation(*) = new; end
end
Z_AXIS = Geom::Vector3d.new(0, 0, 1)
TextAlignLeft = 0

module Sketchup
  class Color; attr_accessor :alpha; def initialize(*c) = (raise "warna #{c}" unless c.all? { |v| (0..255).cover?(v) }); end
  module Atribut
    def set_attribute(d, k, v) = ((@at ||= {})[[d, k]] = v)
    def get_attribute(d, k, b = nil) = (@at ||= {}).fetch([d, k], b)
  end
  class Entity; include Atribut; attr_accessor :layer, :name, :material; end
  Batas = Struct.new(:min, :max)
  class Edge < Entity; attr_accessor :faces, :soft, :smooth, :hidden; def initialize = @faces = []; end
  class Face < Entity
    attr_reader :normal, :titik
    def initialize(p, m)
      @titik = p
      @material = m
      n = [0.0, 0.0, 0.0]
      p.each_with_index { |a, i| b = p[(i + 1) % p.length]; n[0] += (a.y - b.y) * (a.z + b.z); n[1] += (a.z - b.z) * (a.x + b.x); n[2] += (a.x - b.x) * (a.y + b.y) }
      @normal = Geom::Vector3d.new(*n)
      raise 'muka tanpa luas' if @normal.length < 1e-9
      @normal.normalize!
      raise "muka tidak datar #{p.map(&:a)}" if p.any? { |q| (0..2).sum { |i| [@normal.x, @normal.y, @normal.z][i] * (q.a[i] - p[0].a[i]) }.abs > 0.02 }
    end
  end
  class Text < Entity; end
  class SectionPlane < Entity; end
  class Group < Entity
    def transform!(_t) = self
    def entities = @e ||= Entities.new
    def definition = Struct.new(:entities).new(entities)
    def bounds = entities.kotak
  end
  class Instance < Entity
    attr_reader :definition
    def initialize(d, t) = (@definition, @t = d, t)
    def titik = @definition.entities.titik.map { |p| @t.pakai(p) }
  end
  class Entities
    include Enumerable
    attr_accessor :active_section_plane
    def initialize = (@l = []; @tepi = {})
    def each(&b) = @l.each(&b)
    def length = @l.length
    def add_group = Group.new.tap { |g| @l << g }
    def add_instance(d, t) = Instance.new(d, t).tap { |g| @l << g; d.instances << g }
    def add_text(_s, _p) = Text.new.tap { |g| @l << g }
    def add_3d_text(*_a) = true
    def add_section_plane(_p) = SectionPlane.new.tap { |g| @l << g }
    def add_faces_from_mesh(m, _h, b, _c)
      m.poli.each do |p|
        f = Face.new(p, b)
        @l << f
        k = p.map { |q| q.a.map { |v| (v / 0.002).round } }
        k.each_with_index { |a, i| s = [a, k[(i + 1) % k.length]].sort; e = @tepi[s] ||= Edge.new.tap { |x| @l << x }; e.faces << f }
      end
      $terbuka = ($terbuka || 0) + @tepi.values.count { |e| e.faces.length == 1 }
    end
    def erase_entities(x) = (h = x.to_h { |e| [e, true] }.compare_by_identity; x.each { |e| h[e] = true }; @l.reject! { |e| h[e] })
    def titik = @l.flat_map { |e| e.is_a?(Face) ? e.titik : e.is_a?(Group) ? e.entities.titik : e.is_a?(Instance) ? e.titik : [] }
    def kotak = (t = titik.map(&:a).transpose; Batas.new(Geom::Point3d.new(*t.map(&:min)), Geom::Point3d.new(*t.map(&:max))))
  end
  class Definisi < Entity
    attr_reader :entities, :instances
    def initialize = (@entities = Entities.new; @instances = [])
  end
  class Daftar
    include Enumerable
    def initialize(k) = (@k = k; @l = {})
    def each(&b) = @l.values.each(&b)
    def [](n) = @l[n]
    def add(n) = (@l[n] ||= @k.new.tap { |q| q.name = n })
    def remove(d) = @l.delete(d.name)
    alias erase remove
    attr_accessor :selected_page
  end
  class Lapis < Entity; attr_accessor :visible; end
  class Bahan < Entity; attr_accessor :color, :alpha; end
  class Halaman < Entity; attr_accessor :transition_time, :camera; end
  class Camera; attr_writer :perspective, :fov; def initialize(a, b, u) = (raise 'kamera sejajar' if Geom::Vector3d.new(*(0..2).map { |i| b.a[i] - a.a[i] }).angle_between(u).then { |s| s < 0.01 || s > 3.13 }); end
  class Pandangan
    attr_accessor :camera
    def zoom_extents = self
    def write_image(o) = (File.binwrite(o[:filename], "\x89PNG tiruan"); true)
  end
  class Model < Entity
    attr_reader :path, :entities, :layers, :materials, :definitions, :pages, :active_view, :rendering_options
    def initialize = (@path = ''; @entities = Entities.new; @layers = Daftar.new(Lapis); @materials = Daftar.new(Bahan); @definitions = Daftar.new(Definisi); @pages = Daftar.new(Halaman); @active_view = Pandangan.new; @rendering_options = {}; @ubah = false)
    def title = File.basename(@path, '.skp')
    def modified? = @ubah
    def options = { 'UnitsOptions' => {} }
    def start_operation(*) = @ubah = true
    def commit_operation = true
    def abort_operation = true
    def save(p = @path) = (@path = p; File.write(p, 'skp'); @ubah = false; true)
    def save_copy(p) = (File.write(p, 'skp lama'); true)
  end
  class << self
    def active_model = @m ||= Model.new
    def version = '24.0.0'
    def platform = :platform_osx
    def ganti_model = @m = Model.new
  end
end

module UI
  @t = {}
  class << self
    attr_reader :t
    def start_timer(s, ulang = false, &b) = (i = (@n = (@n || 0) + 1); @t[i] = [s, ulang, b, Time.now.to_f + s]; i)
    def stop_timer(i) = @t.delete(i)
    def putar
      @t.to_a.each { |i, (s, u, b, w)| next if Time.now.to_f < w; u ? @t[i][3] = Time.now.to_f + s : @t.delete(i); b.call }
      sleep 0.005
    end
  end
end

module Layout
  class Gaya; %w[stroked stroke_width stroke_color stroke_pattern solid_filled fill_color font_family font_size text_bold text_color].each { |n| attr_accessor n }; end
  class Style; STROKE_PATTERN_DASH = 1; end
  class Benda; attr_accessor :style; def initialize(*) = @style = Gaya.new; def transform!(_t) = self; end
  class Path < Benda; def append_point(_p) = nil; def close = nil; end
  class Ellipse < Benda; end
  class Image < Benda; def initialize(f, b) = (super; raise "gambar tidak ada #{f}" unless File.exist?(f)); end
  class Group < Benda; def initialize(l) = (super; raise 'grup kosong' if l.length < 2); end
  class FormattedText < Benda
    ANCHOR_TYPE_BOTTOM_LEFT, ANCHOR_TYPE_BOTTOM_CENTER, ANCHOR_TYPE_BOTTOM_RIGHT = 1, 2, 3
    def initialize(s, _p, j) = (super; raise 'teks kosong' if s.to_s.empty? || j.nil?)
  end
  class Document
    DECIMAL_MILLIMETERS = 5
    Info = Struct.new(:width, :height)
    N = Struct.new(:name)
    class L < Array; def add(n) = (push(N.new(n)); last); end
    attr_accessor :units, :precision, :grid_snap_enabled
    attr_reader :page_info, :layers, :pages, :jumlah
    def initialize = (@page_info = Info.new; @layers = L.new([N.new('Default')]); @pages = L.new([N.new('1')]); @jumlah = 0)
    def add_entity(e, l, p) = (raise 'tidak lengkap' unless e && l && p; @jumlah += 1)
    def save(f) = File.write(f, "#{@pages.length} lembar, #{@jumlah} grup")
  end
end

load File.expand_path('../ruby/ksa_ipal/jembatan.rb', __dir__)
akhir = Time.now + (ENV['LAMA'] || 60).to_f
UI.putar while Time.now < akhir && !File.exist?(KSAIpal.antre('stop'))
