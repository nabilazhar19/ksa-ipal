# encoding: UTF-8
# Membangun model dari model.json. Semua keputusan desain ada di data; di sini hanya menggambar.
module KSAIpal
  class Bangun
    IN = 1 / 25.4
    AT = 'ksa_ipal'

    def initialize(data, opsi)
      @d = data
      @o = opsi
      @m = Sketchup.active_model
      raise 'Tidak ada model yang terbuka di SketchUp.' unless @m
    end

    def kerja
      punya = @m.get_attribute(AT, 'kunci')
      ub = []
      if punya
        raise "Model yang terbuka milik proyek ksa-ipal lain (#{@m.title}). Buka model proyek ini dulu." if punya != @d['kunci']
        ub = Bangun.ubahan(@m)
        return { 'dibangun' => false, 'ubahan' => ub } if ub.any? && !@o['timpa']
      elsif @m.entities.length > 0 && !@o['di_model_ini']
        raise "Model yang terbuka (#{@m.title.empty? ? 'belum bernama' : @m.title}) berisi gambar lain. Buka model kosong atau model proyek ini, lalu ulangi."
      end
      arsip if punya && !@m.path.empty?
      @m.start_operation('ksa-ipal: bangun model', true)
      begin
        satuan
        bersih
        tag
        benda
        pasang
        label
        tulisan
        adegan
        @m.set_attribute(AT, 'kunci', @d['kunci'])
        @m.set_attribute(AT, 'revisi', @d['revisi'])
        @m.commit_operation
      rescue StandardError
        @m.abort_operation
        raise
      end
      simpan
      { 'dibangun' => true, 'ubahan' => ub, 'path' => @m.path, 'benda' => milik.length, 'komponen' => @def.length, 'scene' => @m.pages.map(&:name), 'arsip' => @arsip }
    end

    def self.ubahan(m)
      return [] unless m && m.get_attribute(AT, 'kunci')
      daftar = m.get_attribute(AT, 'daftar', '').split("\n")
      ada = m.entities.select { |e| e.get_attribute(AT, 'nama') }
      o = []
      ada.each do |e|
        n = e.get_attribute(AT, 'nama')
        b = e.get_attribute(AT, 'sidik').to_s.split(',').map(&:to_f)
        s = sidik(e)
        next if b.length == s.length && b.zip(s).all? { |x, y| (x - y).abs < 1.0 }
        lo = (0..2).map { |i| (s[i] - b[i]).round }
        hi = (3..5).map { |i| (s[i] - b[i]).round }
        o << { 'jenis' => lo == hi && s[6] == b[6] ? 'digeser' : 'diubah', 'nama' => n, 'geser_mm' => lo, 'kotak_mm' => s[0, 6].map(&:round) }
      end
      (daftar - ada.map { |e| e.get_attribute(AT, 'nama') }).each { |n| o << { 'jenis' => 'dihapus', 'nama' => n } }
      m.entities.each do |e|
        next if e.get_attribute(AT, 'nama') || e.get_attribute(AT, 'bantu')
        next unless e.respond_to?(:definition) || e.is_a?(Sketchup::Face)
        o << { 'jenis' => 'ditambah', 'nama' => e.respond_to?(:name) && !e.name.to_s.empty? ? e.name : e.class.name.split('::').last, 'kotak_mm' => sidik(e)[0, 6].map(&:round) }
      end
      o
    end

    # letak kotak pembungkus (mm) dan jumlah isi, cukup untuk mengenali benda yang digeser, diubah, atau dihapus sebagian
    def self.sidik(e)
      b = e.bounds
      a = [b.min, b.max].flat_map { |p| [p.x, p.y, p.z].map { |v| (v.to_f * 25.4).round(1) } }
      a << (e.respond_to?(:definition) ? e.definition.entities.length : 0)
    end

    def self.foto(q)
      m = Sketchup.active_model
      v = m.active_view
      if q['scene']
        pg = m.pages.find { |x| x.name == q['scene'] } || raise("Scene tidak ada: #{q['scene']}. Yang ada: #{m.pages.map(&:name).join(', ')}")
        t = pg.transition_time
        pg.transition_time = 0
        m.pages.selected_page = pg
        pg.transition_time = t
        v.camera = pg.camera
      end
      raise 'SketchUp gagal menulis gambar.' unless v.write_image(filename: q['file'], width: q['lebar'] || 1600, height: q['tinggi'] || 1000, antialias: true)
      { 'file' => q['file'], 'scene' => m.pages.map(&:name) }
    end

    private

    def pt(p)
      Geom::Point3d.new(p[0] * IN, p[1] * IN, p[2] * IN)
    end

    def milik
      @m.entities.select { |e| e.get_attribute(AT, 'nama') }
    end

    def satuan
      u = @m.options['UnitsOptions']
      u['LengthFormat'] = 0
      u['LengthUnit'] = 2
      u['LengthPrecision'] = 0
    end

    # hanya benda buatan skill ini yang dihapus; gambar tambahan user tetap ada
    def bersih
      x = @m.entities.select { |e| e.get_attribute(AT, 'nama') || e.get_attribute(AT, 'bantu') }
      @m.entities.active_section_plane = nil
      @m.entities.erase_entities(x) unless x.empty?
      @m.pages.to_a.each { |g| @m.pages.erase(g) if g.get_attribute(AT, 'bantu') }
      (@m.definitions.respond_to?(:remove) ? @m.definitions.to_a : []).each { |d| @m.definitions.remove(d) if d.get_attribute(AT, 'bantu') && d.instances.empty? }
    end

    def tag
      @tag = {}
      @d['tag'].each { |k, n| @tag[k] = @m.layers[n] || @m.layers.add(n) }
      @bahan = {}
    end

    def bahan(k)
      return nil if k.nil?
      @bahan[k] ||= begin
        n = "KSA #{k}"
        b = @m.materials[n] || @m.materials.add(n)
        h = @d['warna'][k] || '#999999'
        b.color = Sketchup::Color.new(h[1, 2].hex, h[3, 2].hex, h[5, 2].hex)
        b.alpha = @d['tembus'][k] if @d['tembus'][k]
        b
      end
    end

    def isi(ent, muka, b)
      mesh = Geom::PolygonMesh.new(muka.sum(&:length), muka.length)
      muka.each { |f| mesh.add_polygon(f.map { |p| pt(p) }) }
      ent.add_faces_from_mesh(mesh, 0, bahan(b), nil)
    end

    # garis di antara dua muka sebidang dihapus, lengkungan pipa dihaluskan
    def rapikan(ent)
      buang = []
      ent.grep(Sketchup::Edge).each do |e|
        f = e.faces
        next buang << e if f.empty?
        next unless f.length == 2
        a = f[0].normal.angle_between(f[1].normal)
        if a < 0.002 && f[0].material == f[1].material then buang << e
        elsif a < 0.65 then e.soft = e.smooth = true
        end
      end
      ent.erase_entities(buang) unless buang.empty?
    end

    def isi_bagian(ent, bagian)
      bagian = bagian.reject { |_, f| f.empty? }
      if bagian.length == 1
        isi(ent, bagian[0][1], bagian[0][0])
        rapikan(ent)
      else
        bagian.each do |b, f|
          g = ent.add_group
          isi(g.entities, f, b)
          rapikan(g.entities)
        end
      end
    end

    def catat(e, nama, tag)
      n = nama
      i = 1
      n = "#{nama} (#{i += 1})" while @nama[n]
      @nama[n] = true
      e.name = n
      e.layer = @tag[tag] if @tag[tag]
      e.set_attribute(AT, 'nama', n)
    end

    def benda
      @nama = {}
      @d['benda'].each do |b|
        g = @m.entities.add_group
        isi_bagian(g.entities, b['bagian'])
        g.entities.grep(Sketchup::Edge).each { |e| e.hidden = true } if b['tanpa_garis']
        catat(g, b['nama'], b['tag'])
        g.set_attribute(AT, 'info', b['info']) unless b['info'].empty?
      end
    end

    def komponen(n)
      @def[n] ||= begin
        q = @d['definisi'][n]
        c = @m.definitions.add("KSA #{n}")
        isi_bagian(c.entities, q['bagian'])
        c.set_attribute(AT, 'bantu', true)
        q['info'].each { |k, v| c.set_attribute(AT, k, v) }
        c
      end
    end

    def pasang
      @def = {}
      @d['pasang'].group_by { |q| [q['tag'], q['grup'].to_s] }.each do |(t, nama), l|
        g = @m.entities.add_group
        l.each do |q|
          x = Geom::Vector3d.new(*q['x'])
          z = Geom::Vector3d.new(*q['z'])
          i = g.entities.add_instance(komponen(q['definisi']), Geom::Transformation.axes(pt(q['o']), x, z * x, z))
          i.material = bahan(q['bahan']) if q['bahan']
          i.name = q['kode'] unless q['kode'].to_s.empty?
        end
        catat(g, nama.empty? ? @d['tag'][t].to_s : nama, t)
      end
      milik.each { |e| e.set_attribute(AT, 'sidik', Bangun.sidik(e).join(',')) }
      @m.set_attribute(AT, 'daftar', @nama.keys.join("\n"))
    end

    # tulisan rebah di tanah atau atap, terbaca dari atas dan dari selatan
    def tulisan
      (@d['tulisan'] || []).each do |q|
        g = @m.entities.add_group
        g.entities.add_3d_text(q['teks'], TextAlignLeft, 'Arial', true, false, q['tinggi'] * IN, 0.0, 0.0, true, 0.0)
        g.entities.grep(Sketchup::Edge).each { |e| e.hidden = true }
        g.entities.grep(Sketchup::Face).each { |f| f.material = f.back_material = bahan(q['bahan']) }
        g.transform!(Geom::Transformation.translation(pt(q['p']).to_a))
        g.name = q['teks']
        g.layer = @tag[q['tag']]
        g.set_attribute(AT, 'bantu', true)
      end
    end

    def label
      @d['label'].each do |q|
        t = @m.entities.add_text(q['teks'], pt(q['p']))
        t.layer = @tag['label']
        t.set_attribute(AT, 'bantu', true)
      end
    end

    def adegan
      lo = [@d['luar'][0], @d['luar'][2], @d['tinggi'][0]]
      hi = [@d['luar'][1], @d['luar'][3], @d['tinggi'][1]]
      c = pt((0..2).map { |i| (lo[i] + hi[i]) / 2.0 })
      jauh = lo.zip(hi).map { |a, b| b - a }.max * 3 * IN
      ro = @m.rendering_options
      putih = Sketchup::Color.new(255, 255, 255)
      { 'DisplaySectionCuts' => true, 'DisplaySectionPlanes' => false, 'DrawHorizon' => false, 'DrawGround' => false, 'BackgroundColor' => putih,
        'SectionCutFilled' => true, 'SectionDefaultFillColor' => Sketchup::Color.new(150, 156, 160), 'SectionDefaultCutColor' => Sketchup::Color.new(58, 68, 78), 'SectionCutWidth' => 2 }.each { |k, v| ro[k] = v }
      @m.styles.update_selected_style if @m.respond_to?(:styles) # tanpa ini gaya lama kembali saat scene dibuka
      bidang = {}
      semua = @d['adegan']
      semua.each do |a|
        next unless a['potong']
        s = 'xyz'.index(a['potong'][0])
        p = [0, 0, 0]
        p[s] = a['potong'][1]
        sp = @m.entities.add_section_plane([pt(p), Geom::Vector3d.new(*a['arah'])])
        sp.name = a['nama'] if sp.respond_to?(:name=)
        sp.layer = @tag['potong']
        sp.set_attribute(AT, 'bantu', true)
        bidang[a['nama']] = sp
      end
      semua.each do |a|
        @tag.each { |k, l| l.visible = a['hanya'] ? a['hanya'].include?(k) : !(a['tanpa'] || []).include?(k) }
        @tag['potong'].visible = true if a['potong']
        @m.entities.active_section_plane = bidang[a['nama']]
        v = Geom::Vector3d.new(*a['arah'])
        v.normalize!
        cam = Sketchup::Camera.new(c.offset(v.reverse, jauh), c, a['atas'] ? Geom::Vector3d.new(*a['atas']) : Z_AXIS)
        cam.perspective = !a['paralel']
        cam.fov = 32 unless a['paralel']
        @m.active_view.camera = cam
        @m.active_view.zoom_extents
        pg = @m.pages.add(a['nama'])
        pg.transition_time = 0.5
        pg.set_attribute(AT, 'bantu', true)
      end
      @m.entities.active_section_plane = nil
      p1 = @m.pages.find { |g| g.name == semua[0]['nama'] }
      @m.pages.selected_page = p1 if p1
    end

    def arsip
      return unless @o['arsip']
      FileUtils.mkdir_p(File.dirname(@o['arsip']))
      return if File.exist?(@o['arsip'])
      raise 'Cadangan versi lama gagal disimpan, model tidak diubah.' unless @m.save_copy(@o['arsip'])
      @arsip = @o['arsip']
    end

    # selalu di jendela dan file yang sama; file orang lain tidak pernah ditimpa
    def simpan
      if @m.path.empty?
        FileUtils.mkdir_p(File.dirname(@o['simpan']))
        raise "File #{@o['simpan']} sudah ada. Buka file itu di SketchUp, lalu ulangi." if File.exist?(@o['simpan'])
        ok = @m.save(@o['simpan'])
      else
        ok = @m.save
      end
      raise 'Model sudah dibangun tetapi gagal disimpan. Simpan manual dengan Cmd+S atau Ctrl+S.' unless ok
    end
  end
end
