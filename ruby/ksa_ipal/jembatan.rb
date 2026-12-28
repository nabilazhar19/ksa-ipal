# encoding: UTF-8
# Antrean perintah: masuk/ID.json dibaca tiap setengah detik, jawabannya ditulis ke keluar/ID.json.
require 'json'
require 'fileutils'

module KSAIpal
  VERSI = '1.2.0' unless defined?(VERSI)
  DI_SINI = File.dirname(File.expand_path(__FILE__.dup.force_encoding('UTF-8'))) unless defined?(DI_SINI)

  class << self
    def rumah
      return ENV['KSA_IPAL_HOME'].dup.force_encoding('UTF-8') if ENV['KSA_IPAL_HOME']
      if Sketchup.platform == :platform_win
        File.join(ENV['LOCALAPPDATA'].dup.encode('UTF-8').tr('\\', '/'), 'ksa-ipal')
      else
        File.join(ENV['HOME'].dup.force_encoding('UTF-8'), 'Library', 'Application Support', 'ksa-ipal')
      end
    end

    def antre(*a)
      File.join(rumah, 'jembatan', *a)
    end

    def baca(file)
      JSON.parse(File.open(file, 'r:BOM|UTF-8', &:read))
    end

    # tulis ke nama sementara dulu supaya pembaca tidak pernah melihat file setengah jadi
    def tulis(file, isi)
      s = file + '.sementara'
      File.open(s, 'w:UTF-8') { |f| f.write(JSON.generate(isi)) }
      File.rename(s, file)
    end

    def keadaan
      m = Sketchup.active_model
      { 'versi' => VERSI, 'sketchup' => Sketchup.version, 'pid' => Process.pid, 'waktu' => Time.now.to_i,
        'model' => m ? { 'judul' => m.title, 'path' => m.path, 'berubah' => m.modified?, 'kosong' => m.entities.length.zero?,
                         'kunci' => m.get_attribute('ksa_ipal', 'kunci'), 'revisi' => m.get_attribute('ksa_ipal', 'revisi') } : nil }
    end

    def jalankan(q)
      case q['perintah']
      when 'status' then keadaan
      when 'bangun' then Bangun.new(baca(q['file']), q).kerja
      when 'ubahan' then { 'ubahan' => Bangun.ubahan(Sketchup.active_model) }
      when 'foto' then Bangun.foto(q)
      when 'layout' then return LayOutKSA.mulai(q)
      when 'ruby' then { 'hasil' => eval(q['kode'], TOPLEVEL_BINDING.dup, 'ksa-ipal').inspect[0, 20_000] }
      else raise "Perintah tidak dikenal: #{q['perintah']}"
      end
    end

    def jawab(id, isi)
      tulis(antre('keluar', "#{id}.json"), isi)
    end

    def denyut
      return if @sibuk
      @sibuk = true
      t = Time.now.to_i
      if t - (@hidup || 0) >= 2
        @hidup = t
        tulis(antre('hidup.json'), keadaan)
      end
      f = Dir.children(antre('masuk')).select { |n| n.end_with?('.json') }.min_by { |n| File.mtime(antre('masuk', n)) }
      return unless f
      id = File.basename(f, '.json')
      file = antre('masuk', f)
      q = baca(file)
      File.delete(file)
      return if q['batas'] && Time.now.to_i > q['batas'] # pengirim sudah menyerah menunggu
      begin
        h = jalankan(q.merge('id' => id))
        jawab(id, { 'ok' => true, 'hasil' => h }) unless h == :nanti
      rescue Exception => e # termasuk SyntaxError dari perintah ruby
        jawab(id, { 'ok' => false, 'galat' => e.instance_of?(RuntimeError) ? e.message : "#{e.class}: #{e.message}", 'jejak' => (e.backtrace || []).first(6) })
      end
    rescue StandardError => e
      puts "ksa-ipal: #{e.message}"
    ensure
      @sibuk = false
    end

    def nyala
      %w[masuk keluar].each { |d| FileUtils.mkdir_p(antre(d)) }
      begin
        File.chmod(0o700, antre)
      rescue StandardError
        nil # Windows: folder profil sudah milik user ini saja
      end
      UI.stop_timer(@timer) if @timer
      @timer = UI.start_timer(0.5, true) { denyut }
      true
    end
  end
end

load File.join(KSAIpal::DI_SINI, 'bangun.rb')
load File.join(KSAIpal::DI_SINI, 'layout.rb')
KSAIpal.nyala
