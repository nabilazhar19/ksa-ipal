# encoding: UTF-8
# Menulis file LayOut dari gambar.json: garis dan teks asli LayOut, satu lembar tiap denyut supaya SketchUp tidak terlihat macet.
module KSAIpal
  module LayOutKSA
    IN = 1 / 25.4
    LAPIS = ['MODEL', 'HATCH', 'GARIS POTONG', 'DIMENSI', 'AS', 'NOTASI', 'TEKS', 'KOP'].freeze

    class << self
      def mulai(q)
        raise 'LayOut tidak tersedia di SketchUp versi ini.' unless defined?(Layout::Document)
        raise 'Pembuatan LayOut sebelumnya belum selesai.' if @kerja
        data = KSAIpal.baca(q['file'])
        # satu file tiap bidang (AR, ST, PL, EL) supaya LayOut ringan dibuka
        @kerja = { q: q, antre: data.group_by { |l| l['no'][0, 2] }.map { |b, l| [b, l] }, file: [], jumlah: 0 }
        langkah
        :nanti
      end

      def langkah
        UI.start_timer(0.05, false) do
          begin
            if maju then langkah
            else
              k = @kerja
              @kerja = nil
              KSAIpal.jawab(k[:q]['id'], { 'ok' => true, 'hasil' => { 'file' => k[:file], 'lembar' => k[:jumlah] } })
            end
          rescue StandardError => e
            id = @kerja && @kerja[:q]['id']
            @kerja = nil
            KSAIpal.jawab(id, { 'ok' => false, 'galat' => "#{e.class}: #{e.message}", 'jejak' => e.backtrace.first(6) }) if id
          end
        end
      end

      def maju
        k = @kerja
        return false if k[:antre].empty?
        bidang, lembar = k[:antre][0]
        unless k[:dok]
          k[:dok] = dokumen(lembar[0]['ukuran'])
          k[:ke] = 0
        end
        halaman(k[:dok], lembar[k[:ke]], k[:ke])
        k[:ke] += 1
        k[:jumlah] += 1
        if k[:ke] >= lembar.length
          f = k[:q]['keluar'].sub('{bidang}', bidang)
          k[:dok].save(f)
          k[:file] << f
          k[:dok] = nil
          k[:antre].shift
        end
        true
      end

      def dokumen(ukuran)
        d = Layout::Document.new
        d.page_info.width = ukuran[0] * IN
        d.page_info.height = ukuran[1] * IN
        d.units = Layout::Document::DECIMAL_MILLIMETERS
        d.precision = 1.0
        d.grid_snap_enabled = false
        d.layers.first.name = LAPIS[0]
        LAPIS[1..-1].each { |n| d.layers.add(n) }
        d
      end

      def halaman(d, l, i)
        pg = i.zero? ? d.pages.first : d.pages.add(l['no'])
        pg.name = "#{l['no']} #{l['judul'].tr("\n", ' ')}"
        @t = l['ukuran'][1]
        lapis = {}
        d.layers.each { |y| lapis[y.name] = y }
        # urutan gambar dijaga: potongan berurutan dengan lapis yang sama jadi satu grup
        l['isi'].chunk_while { |a, b| a['lapis'] == b['lapis'] }.each do |isi|
          e = isi.map { |q| bentuk(q) }.compact
          next if e.empty?
          d.add_entity(e.length > 1 ? Layout::Group.new(e) : e[0], lapis[isi[0]['lapis']] || d.layers.first, pg)
        end
      end

      def pt(x, y)
        Geom::Point2d.new(x * IN, (@t - y) * IN)
      end

      def warna(c)
        Sketchup::Color.new(c[0], c[1], c[2])
      end

      def gaya(e, q)
        s = e.style
        if q['t'].to_f > 0
          s.stroked = true
          s.stroke_width = q['t'] * 72 / 25.4
          s.stroke_color = warna(q['w'])
          s.stroke_pattern = Layout::Style::STROKE_PATTERN_DASH if q['putus']
        else
          s.stroked = false
        end
        s.solid_filled = !q['isi'].nil?
        if q['isi']
          c = warna(q['isi'])
          c.alpha = (q['tembus'] * 255).round if q['tembus'] # air digambar tembus di atas benda di belakangnya
          s.fill_color = c
        end
        e.style = s
        e
      end

      def jalur(p, tutup)
        a = [p[0]]
        p[1..-1].each { |v| a << v if (v[0] - a[-1][0]).abs + (v[1] - a[-1][1]).abs > 0.02 }
        a.pop if tutup && a.length > 2 && (a[0][0] - a[-1][0]).abs + (a[0][1] - a[-1][1]).abs <= 0.02
        return nil if a.length < 2
        e = Layout::Path.new(pt(*a[0]), pt(*a[1]))
        a[2..-1].each { |v| e.append_point(pt(*v)) }
        e.close if tutup && a.length > 2
        e
      end

      def bentuk(q)
        case q['j']
        when 'garis'
          e = jalur(q['p'], q['tutup'])
          e && gaya(e, q)
        when 'bidang'
          # bidang berlubang: lubang disambung ke tepi luar supaya isian warnanya benar, garis tepinya digambar terpisah
          a = []
          if q['isi']
            r = q['lubang'].reduce(q['luar']) { |o, h| gabung(o, h) }
            e = jalur(r, true)
            a << gaya(e, q.merge('t' => 0)) if e
          end
          ([q['luar']] + q['lubang']).each { |r| (e = jalur(r, true)) && a << gaya(e, q.merge('isi' => nil)) } if q['t'].to_f > 0
          a.length > 1 ? Layout::Group.new(a) : a[0]
        when 'lingkar'
          x, y = q['p']
          b = Geom::Bounds2d.new(pt(x - q['r'], y + q['r']), pt(x + q['r'], y - q['r']))
          gaya(Layout::Ellipse.new(b), q)
        when 'png'
          x, y = q['p']
          w, h = q['ukuran']
          Layout::Image.new(q['file'], Geom::Bounds2d.new(pt(x, y + h), pt(x + w, y)))
        when 'teks'
          f = Layout::FormattedText
          j = { 'kiri' => f::ANCHOR_TYPE_BOTTOM_LEFT, 'tengah' => f::ANCHOR_TYPE_BOTTOM_CENTER, 'kanan' => f::ANCHOR_TYPE_BOTTOM_RIGHT }[q['rata']]
          p = q['p']
          turun = q['h'] * 0.3 # jangkar LayOut di bawah kaki huruf, data memakai garis dasar huruf
          r = q['putar'].to_f * Math::PI / 180
          e = f.new(q['s'], pt(p[0] + turun * Math.sin(r), p[1] - turun * Math.cos(r)), j)
          s = e.style
          s.font_family = 'Arial Narrow'
          s.font_size = q['h'] / 0.716 * 72 / 25.4
          s.text_bold = q['tebal'] ? true : false
          s.text_color = warna(q['w'])
          e.style = s
          e.transform!(Geom::Transformation2d.rotation(pt(p[0] + turun * Math.sin(r), p[1] - turun * Math.cos(r)), -r)) if r.abs > 0.001
          e
        end
      end

      def gabung(o, h)
        i, j = (0...o.length).to_a.product((0...h.length).to_a).min_by { |a, b| (o[a][0] - h[b][0])**2 + (o[a][1] - h[b][1])**2 }
        o[0..i] + h[j..-1] + h[0..j] + o[i..-1]
      end
    end
  end
end
