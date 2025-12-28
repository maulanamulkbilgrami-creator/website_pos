from flask import Flask, render_template, request, jsonify, session
import uuid

app = Flask(__name__)
# Secret key diperlukan untuk menggunakan fitur 'session' (keranjang belanja)
app.secret_key = 'super-secret-key-gacoan'

# Data Menu yang merepresentasikan produk di https://mie-gacoan.ola.click/products
# Dalam aplikasi nyata, data ini biasanya diambil dari database (SQL/NoSQL)
MENU_DATABASE = {
    "Mie": [
        {"id": "m1", "nama": "Mie Suit", "harga": 10000, "deskripsi": "Mie gurih tidak pedas dengan taburan ayam.", "img": "mie_suit.jpg"},
        {"id": "m2", "nama": "Mie Gacoan LV 1-4", "harga": 11000, "deskripsi": "Mie manis pedas dengan level pilihan.", "img": "mie_gacoan.jpg"},
        {"id": "m3", "nama": "Mie Hompimpa LV 1-4", "harga": 11000, "deskripsi": "Mie asin pedas yang menggugah selera.", "img": "mie_hompimpa.jpg"},
    ],
    "Dimsum": [
        {"id": "d1", "nama": "Siomay", "harga": 9500, "deskripsi": "Dimsum ayam lembut isi 3 pcs.", "img": "siomay.jpg"},
        {"id": "d2", "nama": "Udang Keju", "harga": 10500, "deskripsi": "Best seller! Udang goreng dengan lumeran keju.", "img": "udang_keju.jpg"},
        {"id": "d3", "nama": "Udang Rambutan", "harga": 10500, "deskripsi": "Bola udang dibalut kulit pangsit renyah.", "img": "udang_rambutan.jpg"},
    ],
    "Minuman": [
        {"id": "b1", "nama": "Es Gobak Sodor", "harga": 9000, "deskripsi": "Es buah segar dengan campuran jelly.", "img": "es_gobak.jpg"},
        {"id": "b2", "nama": "Es Teklek", "harga": 9000, "deskripsi": "Kesegaran buah asli dalam satu gelas.", "img": "es_teklek.jpg"},
        {"id": "b3", "nama": "Es Petak Umpet", "harga": 9000, "deskripsi": "Minuman segar pelepas dahaga.", "img": "es_petak.jpg"},
    ]
}

@app.route('/')
def index():
    """Halaman utama yang menampilkan daftar menu per kategori."""
    return render_template('index.html', menu=MENU_DATABASE)

@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    """Fungsi API untuk menambahkan item ke keranjang belanja di session."""
    data = request.json
    product_id = data.get('id')
    
    if 'cart' not in session:
        session['cart'] = {}
    
    # Cari produk di database
    target_product = None
    for category in MENU_DATABASE.values():
        for product in category:
            if product['id'] == product_id:
                target_product = product
                break
                
    if target_product:
        cart = session['cart']
        if product_id in cart:
            cart[product_id]['quantity'] += 1
        else:
            cart[product_id] = {
                'nama': target_product['nama'],
                'harga': target_product['harga'],
                'quantity': 1
            }
        session['cart'] = cart
        return jsonify({"status": "success", "cart_count": sum(item['quantity'] for item in session['cart'].values())})
    
    return jsonify({"status": "error", "message": "Produk tidak ditemukan"}), 404


@app.route('/api/cart/remove', methods=['POST'])
def remove_from_cart():
    """Hapus atau kurangi kuantitas sebuah item dari keranjang di session.
    Jika `remove_all` True atau kuantitas tersisa 1, item akan dihapus sepenuhnya.
    Jika `remove_all` False, kuantitas akan dikurangi 1.
    """
    data = request.json or {}
    product_id = data.get('id')
    remove_all = data.get('remove_all', True)

    if 'cart' not in session:
        return jsonify({"status": "error", "message": "Keranjang kosong"}), 400

    cart = session['cart']
    if product_id in cart:
        if remove_all or cart[product_id]['quantity'] <= 1:
            cart.pop(product_id)
        else:
            cart[product_id]['quantity'] -= 1
        session['cart'] = cart
        return jsonify({"status": "success", "cart_count": sum(item['quantity'] for item in cart.values())})

    return jsonify({"status": "error", "message": "Produk tidak ditemukan di keranjang"}), 404


@app.route('/api/cart/update', methods=['POST'])
def update_cart():
    """Set kuantitas item di keranjang. Jika quantity <= 0 maka item dihapus."""
    data = request.json or {}
    product_id = data.get('id')
    try:
        quantity = int(data.get('quantity', 0))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Quantity tidak valid"}), 400

    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']

    if quantity <= 0:
        cart.pop(product_id, None)
    else:
        if product_id in cart:
            cart[product_id]['quantity'] = quantity
        else:
            # Jika item belum ada di cart, cari di MENU_DATABASE lalu tambahkan
            target_product = None
            for category in MENU_DATABASE.values():
                for product in category:
                    if product['id'] == product_id:
                        target_product = product
                        break
                if target_product:
                    break

            if not target_product:
                return jsonify({"status": "error", "message": "Produk tidak ditemukan"}), 404

            cart[product_id] = {
                'nama': target_product['nama'],
                'harga': target_product['harga'],
                'quantity': quantity
            }

    session['cart'] = cart
    return jsonify({"status": "success", "cart_count": sum(item['quantity'] for item in cart.values())})

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    """Halaman ringkasan pesanan dan formulir data pelanggan."""
    cart = session.get('cart', {})
    total_harga = sum(item['harga'] * item['quantity'] for item in cart.values())
    
    if request.method == 'POST':
        # Ketika user menekan tombol 'Pesan' — tampilkan struk (receipt) saja.
        nama_pelanggan = request.form.get('nama')
        nomor_meja = request.form.get('meja')
        catatan = request.form.get('catatan')

        # Siapkan data pesanan untuk ditampilkan pada struk.
        order = {
            'nama': nama_pelanggan,
            'meja': nomor_meja,
            'catatan': catatan,
            'items': cart,
            'total': total_harga
        }

        # JANGAN mengosongkan session['cart'] di sini — biarkan user menghapus manual jika perlu.
        return render_template('receipt.html', order=order)

    return render_template('checkout.html', cart=cart, total=total_harga)

@app.route('/api/cart/clear', methods=['POST'])
def clear_cart():
    """Mengosongkan keranjang belanja."""
    session.pop('cart', None)
    return jsonify({"status": "success"})

if __name__ == '__main__':
    # Menjalankan server Flask dalam mode debug agar otomatis reload jika ada perubahan
    app.run(host='0.0.0.0', port=5000, debug=True)